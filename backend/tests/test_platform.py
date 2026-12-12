import os
import shutil
from pathlib import Path

TEST_STORAGE = Path(__file__).resolve().parent / ".test_storage"
if TEST_STORAGE.exists():
    shutil.rmtree(TEST_STORAGE, ignore_errors=True)
TEST_STORAGE.mkdir(parents=True, exist_ok=True)
(TEST_STORAGE / "uploads").mkdir(parents=True, exist_ok=True)
(TEST_STORAGE / "vectordb").mkdir(parents=True, exist_ok=True)

os.environ["DATABASE_URL"] = f"sqlite:///{(TEST_STORAGE / 'test.db').as_posix()}"
os.environ["UPLOAD_DIR"] = str(TEST_STORAGE / "uploads")
os.environ["VECTOR_DB_DIR"] = str(TEST_STORAGE / "vectordb")

import pytest
from fastapi.testclient import TestClient

from app.db.init_db import init_db
from app.main import app
from sample_docs.generate_samples import generate_all

SAMPLE_DIR = Path(__file__).resolve().parents[1] / "sample_docs"


@pytest.fixture(scope="module")
def client():
    generate_all()
    init_db()
    with TestClient(app) as c:
        yield c


def _auth_headers(client: TestClient) -> dict:
    resp = client.post(
        "/api/auth/login",
        json={"email": "analyst@docusphere.ai", "password": "DocuSphere@2026"},
    )
    assert resp.status_code == 200, resp.text
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_health_auth_and_settings(client: TestClient):
    h = client.get("/api/health")
    assert h.status_code == 200
    assert h.json()["status"] == "healthy"

    # Protected route rejects anonymous
    assert client.get("/api/documents").status_code == 401

    # Register new user + verify /me
    reg = client.post(
        "/api/auth/register",
        json={
            "email": "qa_tester@docusphere.ai",
            "password": "TestPassword123",
            "full_name": "QA Tester",
            "organization": "QA Org",
        },
    )
    assert reg.status_code == 201
    qa_headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}
    me = client.get("/api/auth/me", headers=qa_headers)
    assert me.status_code == 200
    assert me.json()["email"] == "qa_tester@docusphere.ai"

    # Settings check
    headers = _auth_headers(client)
    s_res = client.get("/api/settings/llm", headers=headers)
    assert s_res.status_code == 200
    assert s_res.json()["llm_provider"] == "none"


def test_full_multimodal_pipeline_and_ai_workflows(client: TestClient):
    headers = _auth_headers(client)

    sample_files = [
        "Q4_2025_Financial_Report.pdf",
        "Scanned_Vendor_Invoice.png",
        "Scanned_Invoice_Copy.pdf",
        "FY2026_Department_Budget.xlsx",
        "Master_Services_Agreement_V1.docx",
        "Master_Services_Agreement_V2.docx",
        "Master_Services_Agreement_V3.pdf",
    ]

    uploaded_ids = {}
    for fname in sample_files:
        fpath = SAMPLE_DIR / fname
        assert fpath.exists(), f"Missing sample file: {fpath}"
        with open(fpath, "rb") as f:
            res = client.post(
                "/api/documents/upload",
                headers=headers,
                files=[("files", (fname, f, "application/octet-stream"))],
            )
        assert res.status_code == 201, res.text
        doc_obj = res.json()["documents"][0]
        uploaded_ids[fname] = doc_obj["id"]

    # Verify all documents completed processing
    docs_list = client.get("/api/documents", headers=headers)
    assert docs_list.status_code == 200
    by_id = {d["id"]: d for d in docs_list.json()}

    for fname, doc_id in uploaded_ids.items():
        d = by_id[doc_id]
        assert d["processing_status"] == "completed", f"{fname} failed: {d.get('error_message')}"
        assert d["page_count"] >= 1

    # Verify Jobs endpoint
    jobs_res = client.get("/api/documents/jobs", headers=headers)
    assert jobs_res.status_code == 200
    assert len(jobs_res.json()) >= 7

    # Verify XLSX tables extracted
    xlsx_detail = client.get(f"/api/documents/{uploaded_ids['FY2026_Department_Budget.xlsx']}", headers=headers).json()
    assert xlsx_detail["tables_count"] >= 2
    assert any("AI Engineering" in p["combined_text"] for p in xlsx_detail["pages"])

    # Verify Image & Scanned PDF OCR extracted text
    img_detail = client.get(f"/api/documents/{uploaded_ids['Scanned_Vendor_Invoice.png']}", headers=headers).json()
    assert img_detail["ocr_used"] is True
    assert "48,500" in img_detail["pages"][0]["combined_text"] or "INV-2026-0842" in img_detail["pages"][0]["combined_text"]

    scanned_pdf_detail = client.get(f"/api/documents/{uploaded_ids['Scanned_Invoice_Copy.pdf']}", headers=headers).json()
    assert scanned_pdf_detail["ocr_used"] is True

    # Verify Metadata Extraction & Download / Preview
    ext_res = client.get(f"/api/analysis/{uploaded_ids['Scanned_Vendor_Invoice.png']}/extract", headers=headers)
    assert ext_res.status_code == 200
    assert ext_res.json()["metadata"]["author"] == "Unknown"

    dl_res = client.get(f"/api/documents/{uploaded_ids['Q4_2025_Financial_Report.pdf']}/download", headers=headers)
    assert dl_res.status_code == 200
    assert dl_res.content.startswith(b"%PDF")

    # Verify RAG Question Answering with Page Citations
    rag_res = client.post(
        "/api/chat/ask",
        headers=headers,
        json={
            "question": "What was Apex Holdings Q4 2025 total revenue?",
            "document_ids": [uploaded_ids["Q4_2025_Financial_Report.pdf"]],
        },
    )
    assert rag_res.status_code == 200
    ans_msg = rag_res.json()["assistant_message"]
    assert ans_msg["evidence_sufficient"] is True
    assert "48,500,000" in ans_msg["content"]
    assert len(ans_msg["citations"]) >= 1
    assert ans_msg["citations"][0]["page_number"] == 1

    # Verify Hallucination Control (Insufficient Evidence Refusal)
    refusal_res = client.post(
        "/api/chat/ask",
        headers=headers,
        json={"question": "What is the Mars orbital docking station quantum passphrase Z-99?"},
    )
    assert refusal_res.status_code == 200
    ref_msg = refusal_res.json()["assistant_message"]
    assert ref_msg["evidence_sufficient"] is False
    assert "The uploaded documents do not contain sufficient information to establish this answer." in ref_msg["content"]

    # Verify Summarization
    sum_res = client.post(
        f"/api/analysis/{uploaded_ids['Q4_2025_Financial_Report.pdf']}/summarize",
        headers=headers,
        json={"max_sentences": 4},
    )
    assert sum_res.status_code == 200
    assert len(sum_res.json()["summary"]) > 20

    # Verify Hybrid / Semantic Search
    search_res = client.post(
        "/api/search/query",
        headers=headers,
        json={"query": "Cloud AI Infrastructure", "mode": "hybrid"},
    )
    assert search_res.status_code == 200
    assert len(search_res.json()["results"]) >= 1

    # Verify Document Comparison
    cmp_res = client.post(
        "/api/analysis/compare",
        headers=headers,
        json={
            "document_ids": [
                uploaded_ids["Master_Services_Agreement_V1.docx"],
                uploaded_ids["Master_Services_Agreement_V2.docx"],
            ]
        },
    )
    assert cmp_res.status_code == 200
    assert cmp_res.json()["summary"]["total_modified_blocks"] >= 1

    # Verify Three-Version Business Agreement Contract Intelligence
    c3_res = client.post(
        "/api/analysis/contracts/analyze-three-versions",
        headers=headers,
        json={
            "version1_doc_id": uploaded_ids["Master_Services_Agreement_V1.docx"],
            "version2_doc_id": uploaded_ids["Master_Services_Agreement_V2.docx"],
            "version3_doc_id": uploaded_ids["Master_Services_Agreement_V3.pdf"],
        },
    )
    assert c3_res.status_code == 200, c3_res.text
    c3_data = c3_res.json()
    assert len(c3_data["comparison_table"]) >= 4
    rep = c3_data["consolidated_report"]
    assert rep["summary_counts"]["contradictions"] >= 1
    assert rep["summary_counts"]["missing_or_partial"] >= 1
    assert "not constitute legal advice" in rep["legal_disclaimer"].lower()

    # Verify Evaluation Center run
    eval_res = client.post(
        "/api/analytics/evaluation/run",
        headers=headers,
        json={
            "run_name": "Automated Pytest Benchmark",
            "test_cases": [],
            "auto_generate_from_docs": True,
        },
    )
    assert eval_res.status_code == 200, eval_res.text
    ev = eval_res.json()
    assert ev["total_questions"] >= 2
    assert ev["unsupported_answer_rate"] == 0.0

    # Verify Reprocess + Safe Delete
    reproc = client.post(f"/api/documents/{uploaded_ids['Scanned_Invoice_Copy.pdf']}/reprocess", headers=headers)
    assert reproc.status_code == 200
    del_res = client.delete(f"/api/documents/{uploaded_ids['Scanned_Invoice_Copy.pdf']}", headers=headers)
    assert del_res.status_code == 200
    assert client.get(f"/api/documents/{uploaded_ids['Scanned_Invoice_Copy.pdf']}", headers=headers).status_code == 404

    # Verify Dashboard Analytics reflects persisted DB counts
    dash_res = client.get("/api/analytics/dashboard", headers=headers)
    assert dash_res.status_code == 200
    kpis = dash_res.json()["kpis"]
    assert kpis["total_documents"] == 6
    assert kpis["documents_processed"] == 6
    assert kpis["ai_queries_completed"] >= 2

# DocuSphere AI — Multimodal Generative AI Document Intelligence Platform

Enterprise-grade, source-grounded AI document intelligence workspace supporting **PDF (text & scanned)**, **DOCX**, **XLSX**, and **Images (PNG, JPG, JPEG, TIFF)** with OCR, semantic chunking, persistent vector search, RAG Q&A with page-level citations, document comparison, **3-version business agreement contract intelligence**, and measured evaluation reporting.

---

## Key Capabilities

- **Authentication & Workspace Isolation**: JWT-authenticated Login & Registration page (`analyst@docusphere.ai` / `DocuSphere@2026` pre-seeded demo account).
- **Multimodal Processing Pipeline (10-Stage Live Tracking)**:
  - **PDF**: Native text extraction, `find_tables()` table extraction, automatic scanned-page detection + OCR.
  - **DOCX**: Ordered headings, paragraphs, section context, and tables.
  - **XLSX**: Multi-worksheet structured row/column and header extraction.
  - **Images & Scans**: Pillow contrast/upscale preprocessing + ONNX RapidOCR / Tesseract OCR fallback.
- **Classification & Metadata Extraction**: Auto-classifies into Business Agreement, Legal Document, Financial Report, Invoice, Research Paper, General Report, or Other; extracts entities, financial figures, dates, parties, and clauses without inventing missing values (`Unknown` / `Not Found`).
- **Source-Grounded RAG Chat**: Hybrid semantic + lexical retrieval with page/section citations and strict hallucination control (explicitly replies `"The uploaded documents do not contain sufficient information to establish this answer."` when evidence is absent). Clearly labels `AI Model` vs `Grounded Local Fallback`.
- **Document Comparison & 3-Version Contract Intelligence**: Side-by-side comparison of 2–5 documents plus dedicated 3-version business agreement analysis detecting modified clauses, missing clauses, financial/payment differences, contradictions, and non-binding risk observations with exact source references.
- **Analytics & Evaluation Center**: Real-time SQLite/PostgreSQL-backed metrics and live RAG evaluation runs measuring answer correctness, retrieval relevance, citation correctness, evidence coverage, and unsupported answer rate.

---

## Project Structure

```text
Multimodel generative ai document intelligence platform/
├── .env.example
├── README.md
├── backend/
│   ├── .env
│   ├── requirements.txt
│   ├── app/
│   │   ├── main.py
│   │   ├── api/                 # auth, documents, chat, analysis, search, analytics, settings
│   │   ├── core/                # config, JWT & PBKDF2 security
│   │   ├── db/                  # SQLAlchemy engine & DB initializer
│   │   ├── models/              # ORM models (Users, Documents, Pages, Chunks, Jobs, Chat, Contracts, Eval)
│   │   ├── schemas/             # Pydantic request/response schemas
│   │   └── services/
│   │       ├── pipeline.py      # 10-stage background document processor
│   │       ├── processors/      # pdf_processor, docx_processor, xlsx_processor, image_processor, ocr_engine
│   │       ├── analysis/        # classifier_metadata, summarizer, comparison_engine, contract_intelligence
│   │       ├── rag/             # chunker, vector_store, llm_client, rag_pipeline
│   │       └── evaluation/      # evaluator
│   ├── sample_docs/             # generate_samples.py & sample multimodal files
│   ├── storage/                 # uploads/, vectordb/, docusphere.db
│   └── tests/                   # pytest end-to-end integration tests
└── frontend/
    ├── package.json
    ├── vite.config.ts
    └── src/
        ├── App.tsx
        ├── components/
        ├── hooks/
        ├── layouts/
        ├── pages/               # Login + 11 enterprise workspace views
        ├── services/
        ├── styles/
        └── types/
```

---

## Installation & Execution

### 1. Backend Setup
```powershell
cd "backend"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 2. Frontend Setup
```powershell
cd "frontend"
npm install
```

### 3. Run Backend (FastAPI + Uvicorn)
```powershell
cd "backend"
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```
- Interactive Swagger API Docs: **http://127.0.0.1:8000/docs**
- Health Endpoint: **http://127.0.0.1:8000/api/health**

### 4. Run Frontend (React + Vite)
```powershell
cd "frontend"
npm run dev
```
- Web Application URL: **http://localhost:5173**

### 5. Run Automated Tests
```powershell
cd "backend"
.\.venv\Scripts\python.exe -m pytest tests/test_platform.py -v
```

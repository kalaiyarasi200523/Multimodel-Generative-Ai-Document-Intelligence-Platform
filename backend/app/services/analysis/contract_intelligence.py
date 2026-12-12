import difflib
import re
from typing import Any, Dict, List, Optional, Tuple

from app.services.analysis.classifier_metadata import extract_clauses
from app.services.rag.llm_client import generate_grounded_completion


def _normalize_clause_key(title: str) -> str:
    cleaned = re.sub(r"^(?:article|section|clause)\s+[ivx\d\.]+[:.\-\s]*", "", title.lower())
    cleaned = re.sub(r"^\d+(?:\.\d+)*\.?\s*", "", cleaned)
    cleaned = re.sub(r"[^a-z0-9\s]", " ", cleaned)
    return re.sub(r"\s+", " ", cleaned).strip()


def _extract_clauses_fallback(doc_payload: Dict[str, Any]) -> List[Dict[str, Any]]:
    pages = doc_payload["pages"]
    clauses = extract_clauses(pages)
    if clauses:
        return clauses
    # Fallback: treat meaningful paragraphs as pseudo-clauses so comparison still succeeds
    fallback = []
    for p in pages:
        pnum = p["page_number"]
        for idx, para in enumerate(re.split(r"\n\s*\n", (p.get("combined_text") or "").strip()), start=1):
            cleaned = para.strip()
            if len(cleaned) >= 25:
                first_words = " ".join(cleaned.split()[:6])
                fallback.append(
                    {
                        "clause_name": f"Page {pnum} Section {idx}: {first_words}",
                        "page_number": pnum,
                        "content": cleaned,
                    }
                )
    return fallback


def _extract_money_and_terms(text: str) -> Dict[str, List[str]]:
    money = re.findall(r"(?:[$€£₹]\s?\d[\d,]*(?:\.\d{1,2})?(?:\s*(?:million|M|K|USD|EUR))?|\b\d+(?:\.\d+)?%)", text, re.IGNORECASE)
    terms = re.findall(r"(?:\bNet\s+\d+\b|\b\d+\s+(?:calendar\s+|business\s+)?days\b|\b\d+\s+(?:months?|years?)\b)", text, re.IGNORECASE)
    dates = re.findall(
        r"(?:\b(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},?\s+\d{4}\b|\b\d{4}-\d{2}-\d{2}\b)",
        text,
    )
    return {
        "money": sorted(set(m.strip() for m in money)),
        "terms": sorted(set(t.strip() for t in terms)),
        "dates": sorted(set(d.strip() for d in dates)),
    }


def _detect_contradiction(v1: str, v2: str, v3: str) -> Tuple[bool, str]:
    versions = [(label, txt) for label, txt in [("V1", v1), ("V2", v2), ("V3", v3)] if txt and txt != "Not Present"]
    if len(versions) < 2:
        return False, ""

    reasons = []
    # Check conflicting monetary caps / fees
    money_sets = {lbl: set(_extract_money_and_terms(txt)["money"]) for lbl, txt in versions}
    all_money = set().union(*money_sets.values())
    if len(all_money) >= 2 and any(money_sets[lbl] != all_money for lbl, _ in versions if money_sets[lbl]):
        detail = "; ".join(f"{lbl}: {', '.join(sorted(money_sets[lbl])) or 'None'}" for lbl, _ in versions)
        reasons.append(f"Conflicting monetary/percentage values across versions ({detail})")

    # Check conflicting time windows / deadlines (e.g., Net 30 vs Net 60, 15 days vs 45 days)
    term_sets = {lbl: set(t.lower() for t in _extract_money_and_terms(txt)["terms"]) for lbl, txt in versions}
    all_terms = set().union(*term_sets.values())
    if len(all_terms) >= 2 and any(term_sets[lbl] != all_terms for lbl, _ in versions if term_sets[lbl]):
        detail = "; ".join(f"{lbl}: {', '.join(sorted(term_sets[lbl])) or 'None'}" for lbl, _ in versions)
        reasons.append(f"Conflicting time/payment windows ({detail})")

    # Check conflicting dates
    date_sets = {lbl: set(_extract_money_and_terms(txt)["dates"]) for lbl, txt in versions}
    all_dates = set().union(*date_sets.values())
    if len(all_dates) >= 2 and any(date_sets[lbl] != all_dates for lbl, _ in versions if date_sets[lbl]):
        detail = "; ".join(f"{lbl}: {', '.join(sorted(date_sets[lbl])) or 'None'}" for lbl, _ in versions)
        reasons.append(f"Conflicting dates/deadlines ({detail})")

    # Polarity reversal: "shall not" / "prohibited" vs "may" / "shall" without "not"
    neg_flags = {lbl: bool(re.search(r"\b(shall\s+not|must\s+not|may\s+not|prohibited|excluded|no\s+liability|non-refundable)\b", txt, re.IGNORECASE)) for lbl, txt in versions}
    if len(set(neg_flags.values())) > 1:
        reasons.append("Obligation or restriction polarity reversed between versions (prohibitive vs permissive language)")

    # Governing law state/country conflict
    law_mentions = {}
    for lbl, txt in versions:
        m = re.search(r"laws\s+of\s+(?:the\s+State\s+of\s+)?([A-Z][A-Za-z\s]{2,25})", txt)
        if m:
            law_mentions[lbl] = m.group(1).strip(" .,")
    if len(set(law_mentions.values())) >= 2:
        reasons.append(f"Conflicting governing law jurisdictions ({law_mentions})")

    if reasons:
        return True, " | ".join(reasons)
    return False, ""


def _best_clause_match(key: str, content: str, candidates: List[Dict[str, Any]], used_indices: set) -> Optional[int]:
    best_idx = None
    best_score = 0.0
    for idx, cand in enumerate(candidates):
        if idx in used_indices:
            continue
        cand_key = _normalize_clause_key(cand["clause_name"])
        title_sim = difflib.SequenceMatcher(None, key, cand_key).ratio() if key and cand_key else 0.0
        body_sim = difflib.SequenceMatcher(None, content[:400].lower(), cand["content"][:400].lower()).ratio()
        score = 0.65 * title_sim + 0.35 * body_sim
        if title_sim >= 0.72 or score >= 0.56:
            if score > best_score:
                best_score = score
                best_idx = idx
    return best_idx


def analyze_three_contract_versions(
    v1_doc: Dict[str, Any],
    v2_doc: Dict[str, Any],
    v3_doc: Dict[str, Any],
) -> Dict[str, Any]:
    """Perform a complete, evidence-grounded 3-version business agreement comparison & contradiction analysis."""
    c1 = _extract_clauses_fallback(v1_doc)
    c2 = _extract_clauses_fallback(v2_doc)
    c3 = _extract_clauses_fallback(v3_doc)

    used_2 = set()
    used_3 = set()
    aligned_rows: List[Dict[str, Any]] = []

    def build_row(clause_name: str, cl1: Optional[Dict], cl2: Optional[Dict], cl3: Optional[Dict]):
        v1_txt = cl1["content"] if cl1 else "Not Present"
        v2_txt = cl2["content"] if cl2 else "Not Present"
        v3_txt = cl3["content"] if cl3 else "Not Present"

        present_versions = [x for x in [(v1_doc["name"], cl1), (v2_doc["name"], cl2), (v3_doc["name"], cl3)] if x[1] is not None]
        source_doc = ", ".join(f"{name} (p.{c['page_number']})" for name, c in present_versions)
        primary_page = present_versions[0][1]["page_number"] if present_versions else 1

        is_contra, contra_reason = _detect_contradiction(v1_txt, v2_txt, v3_txt)

        if len(present_versions) < 3:
            missing_in = [
                lbl
                for lbl, c in [("Version 1", cl1), ("Version 2", cl2), ("Version 3", cl3)]
                if c is None
            ]
            change_type = "Missing / Omitted Clause" if cl1 is not None and cl3 is None else "Added / Partial Coverage"
            severity = "High" if re.search(r"payment|fee|price|liability|indemn|terminat|confidential|ip|intellectual|governing", clause_name, re.I) else "Medium"
            explanation = f"Clause is absent in {', '.join(missing_in)}."
            if is_contra:
                change_type = "Contradiction & Missing Info"
                severity = "High"
                explanation += f" {contra_reason}"
        elif v1_txt == v2_txt == v3_txt:
            change_type = "Unchanged"
            severity = "Low"
            explanation = "Text is identical across Version 1, Version 2, and Version 3."
        elif is_contra:
            change_type = "Contradiction Detected"
            severity = "High"
            explanation = contra_reason
        else:
            change_type = "Modified Clause"
            sim_1_3 = difflib.SequenceMatcher(None, v1_txt, v3_txt).ratio()
            severity = "High" if sim_1_3 < 0.65 or re.search(r"payment|liability|indemn|terminat|fee|price|deadline", clause_name, re.I) else "Medium"
            explanation = f"Clause wording modified across versions (V1-to-V3 similarity: {round(sim_1_3 * 100, 1)}%)."

        aligned_rows.append(
            {
                "clause_name": clause_name,
                "version_1_content": v1_txt,
                "version_2_content": v2_txt,
                "version_3_content": v3_txt,
                "change_type": change_type,
                "severity": severity,
                "explanation": explanation,
                "source_document": source_doc,
                "page_number": primary_page,
            }
        )

    for cl1 in c1:
        key1 = _normalize_clause_key(cl1["clause_name"])
        idx2 = _best_clause_match(key1, cl1["content"], c2, used_2)
        idx3 = _best_clause_match(key1, cl1["content"], c3, used_3)
        cl2 = c2[idx2] if idx2 is not None else None
        cl3 = c3[idx3] if idx3 is not None else None
        if idx2 is not None:
            used_2.add(idx2)
        if idx3 is not None:
            used_3.add(idx3)
        build_row(cl1["clause_name"], cl1, cl2, cl3)

    for idx2, cl2 in enumerate(c2):
        if idx2 in used_2:
            continue
        key2 = _normalize_clause_key(cl2["clause_name"])
        idx3 = _best_clause_match(key2, cl2["content"], c3, used_3)
        cl3 = c3[idx3] if idx3 is not None else None
        if idx3 is not None:
            used_3.add(idx3)
        build_row(cl2["clause_name"], None, cl2, cl3)

    for idx3, cl3 in enumerate(c3):
        if idx3 in used_3:
            continue
        build_row(cl3["clause_name"], None, None, cl3)

    major_changes = [r for r in aligned_rows if r["change_type"] in {"Modified Clause", "Contradiction Detected", "Contradiction & Missing Info"}]
    missing_info = [r for r in aligned_rows if "Missing" in r["change_type"] or "Partial" in r["change_type"]]
    contradictions = [r for r in aligned_rows if "Contradiction" in r["change_type"]]

    financial_differences = [
        r for r in aligned_rows
        if r["change_type"] != "Unchanged"
        and re.search(r"[$€£₹%]|payment|fee|price|cost|invoice|penalty|budget|compensation|retainer|net\s+\d+", f"{r['clause_name']} {r['version_1_content']} {r['version_2_content']} {r['version_3_content']}", re.I)
    ]
    contractual_differences = [
        r for r in aligned_rows
        if r["change_type"] != "Unchanged"
        and re.search(r"obligation|responsib|terminat|liabilit|indemn|governing|law|confidential|deadline|deliver|sla|warranty|renewal", f"{r['clause_name']} {r['version_1_content']} {r['version_2_content']} {r['version_3_content']}", re.I)
    ]

    # Check standard clauses for insufficient evidence
    combined_all = " ".join(r["clause_name"].lower() for r in aligned_rows)
    insufficient_notices = []
    for expected_topic in ["payment", "termination", "liability", "confidentiality", "governing law", "deliverables"]:
        if expected_topic not in combined_all and not any(
            expected_topic in (r["version_1_content"] + r["version_2_content"] + r["version_3_content"]).lower()
            for r in aligned_rows
        ):
            insufficient_notices.append(
                f"Evidence for '{expected_topic}' terms could not be established across the uploaded agreement versions."
            )

    risk_observations = []
    for c in contradictions:
        risk_observations.append(
            f"[Detected Contradiction - Not a Legal Conclusion] Clause '{c['clause_name']}' exhibits conflicting terms across versions ({c['explanation']}). Source: {c['source_document']}."
        )
    for m in missing_info:
        if m["severity"] == "High":
            risk_observations.append(
                f"[Omission Observation - Not a Legal Conclusion] High-impact clause '{m['clause_name']}' is missing in at least one version ({m['explanation']}). Source: {m['source_document']}."
            )
    if not risk_observations:
        risk_observations.append("No high-severity contradictions or critical clause omissions were detected across the compared versions.")

    evidence_references = [
        {
            "clause_name": r["clause_name"],
            "change_type": r["change_type"],
            "source_document": r["source_document"],
            "page_number": r["page_number"],
        }
        for r in aligned_rows
        if r["change_type"] != "Unchanged"
    ]

    # Optional LLM executive summary enhancement strictly grounded in aligned_rows
    findings_digest = "\n".join(
        f"- {r['clause_name']} [{r['change_type']} | {r['severity']}]: {r['explanation']} ({r['source_document']})"
        for r in aligned_rows[:20]
        if r["change_type"] != "Unchanged"
    )
    sys_prompt = (
        "Summarize these verified 3-version agreement comparison findings. "
        "Explicitly distinguish factual detected differences from risk observations, and do NOT issue legal conclusions or invent facts."
    )
    llm_exec, mode = generate_grounded_completion(
        sys_prompt,
        f"Documents: V1={v1_doc['name']}, V2={v2_doc['name']}, V3={v3_doc['name']}\nFindings:\n{findings_digest}",
        temperature=0.1,
    )

    default_exec = (
        f"Analyzed {len(aligned_rows)} aligned clauses across Version 1 ({v1_doc['name']}), "
        f"Version 2 ({v2_doc['name']}), and Version 3 ({v3_doc['name']}). "
        f"Detected {len(major_changes)} modified/conflicting clauses, {len(contradictions)} contradictions, "
        f"and {len(missing_info)} clauses with missing or partial version coverage. "
        f"All observations below separate factual textual differences from non-binding risk observations."
    )

    consolidated_report = {
        "versions": {
            "version_1": {"id": v1_doc["id"], "name": v1_doc["name"]},
            "version_2": {"id": v2_doc["id"], "name": v2_doc["name"]},
            "version_3": {"id": v3_doc["id"], "name": v3_doc["name"]},
        },
        "executive_summary": llm_exec if llm_exec else default_exec,
        "summary_counts": {
            "total_clauses_analyzed": len(aligned_rows),
            "unchanged": sum(1 for r in aligned_rows if r["change_type"] == "Unchanged"),
            "modified": sum(1 for r in aligned_rows if r["change_type"] == "Modified Clause"),
            "missing_or_partial": len(missing_info),
            "contradictions": len(contradictions),
            "financial_changes": len(financial_differences),
            "contractual_changes": len(contractual_differences),
        },
        "major_changes": major_changes,
        "missing_information": missing_info,
        "contradictions": contradictions,
        "financial_differences": financial_differences,
        "contractual_differences": contractual_differences,
        "risk_observations": risk_observations,
        "legal_disclaimer": "Automated difference detection and risk observations only; this output does not constitute legal advice or a binding legal conclusion.",
        "insufficient_evidence_notices": insufficient_notices,
        "evidence_references": evidence_references,
    }

    return {
        "comparison_table": aligned_rows,
        "consolidated_report": consolidated_report,
        "generation_mode": mode,
    }

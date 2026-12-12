import difflib
import re
from typing import Any, Dict, List


def _extract_paragraphs_with_pages(pages: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    items: List[Dict[str, Any]] = []
    for p in pages:
        pnum = p["page_number"]
        sec = p.get("section_title", f"Page {pnum}")
        text = (p.get("combined_text") or "").strip()
        for para in re.split(r"\n\s*\n|\n", text):
            cleaned = para.strip()
            if len(cleaned) >= 12:
                items.append({"page_number": pnum, "section": sec, "text": cleaned})
    return items


def _extract_signals(text: str) -> Dict[str, List[str]]:
    amounts = re.findall(r"(?:[$€£₹]\s?\d[\d,]*(?:\.\d{1,2})?|\b(?:USD|EUR|GBP|INR)\s?\d[\d,]*(?:\.\d{1,2})?|\b\d+(?:\.\d+)?%)", text, re.IGNORECASE)
    dates = re.findall(
        r"(?:\b(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},?\s+\d{4}\b|\b\d{4}-\d{2}-\d{2}\b|\b\d{1,2}/\d{1,2}/\d{2,4}\b|\bNet\s+\d+\b|\b\d+\s+days\b)",
        text,
        re.IGNORECASE,
    )
    orgs = re.findall(r"\b[A-Z][A-Za-z0-9&\.\-\s]{2,40}?\s+(?:Inc\.|LLC|Ltd\.|Corp\.|Corporation|LLP|Technologies|Solutions)\b", text)
    return {
        "amounts": sorted(set(a.strip() for a in amounts)),
        "dates": sorted(set(d.strip() for d in dates)),
        "entities": sorted(set(o.strip() for o in orgs)),
    }


def compare_multiple_documents(docs_payload: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Compare 2 or more documents for added, removed, modified paragraphs, tables, financials, dates, and entities."""
    base = docs_payload[0]
    base_paras = _extract_paragraphs_with_pages(base["pages"])
    base_lines = [p["text"] for p in base_paras]
    base_full_text = "\n".join(base_lines)
    base_signals = _extract_signals(base_full_text)
    base_tables = sum(len(p.get("tables", [])) for p in base["pages"])

    pairwise_results: List[Dict[str, Any]] = []
    total_added = 0
    total_removed = 0
    total_modified = 0

    for target in docs_payload[1:]:
        target_paras = _extract_paragraphs_with_pages(target["pages"])
        target_lines = [p["text"] for p in target_paras]
        target_full_text = "\n".join(target_lines)
        target_signals = _extract_signals(target_full_text)
        target_tables = sum(len(p.get("tables", [])) for p in target["pages"])

        matcher = difflib.SequenceMatcher(None, base_lines, target_lines)
        added_items = []
        removed_items = []
        modified_items = []
        unchanged_count = 0

        for tag, i1, i2, j1, j2 in matcher.get_opcodes():
            if tag == "equal":
                unchanged_count += (i2 - i1)
            elif tag == "insert":
                for j in range(j1, j2):
                    added_items.append(
                        {
                            "text": target_paras[j]["text"],
                            "target_page": target_paras[j]["page_number"],
                            "section": target_paras[j]["section"],
                        }
                    )
            elif tag == "delete":
                for i in range(i1, i2):
                    removed_items.append(
                        {
                            "text": base_paras[i]["text"],
                            "base_page": base_paras[i]["page_number"],
                            "section": base_paras[i]["section"],
                        }
                    )
            elif tag == "replace":
                b_slice = base_paras[i1:i2]
                t_slice = target_paras[j1:j2]
                pairs = min(len(b_slice), len(t_slice))
                for k in range(pairs):
                    sim = difflib.SequenceMatcher(None, b_slice[k]["text"], t_slice[k]["text"]).ratio()
                    modified_items.append(
                        {
                            "base_text": b_slice[k]["text"],
                            "target_text": t_slice[k]["text"],
                            "base_page": b_slice[k]["page_number"],
                            "target_page": t_slice[k]["page_number"],
                            "similarity": round(sim, 3),
                        }
                    )
                for k in range(pairs, len(b_slice)):
                    removed_items.append(
                        {"text": b_slice[k]["text"], "base_page": b_slice[k]["page_number"], "section": b_slice[k]["section"]}
                    )
                for k in range(pairs, len(t_slice)):
                    added_items.append(
                        {"text": t_slice[k]["text"], "target_page": t_slice[k]["page_number"], "section": t_slice[k]["section"]}
                    )

        total_added += len(added_items)
        total_removed += len(removed_items)
        total_modified += len(modified_items)

        financial_diff = {
            "only_in_base": sorted(set(base_signals["amounts"]) - set(target_signals["amounts"])),
            "only_in_target": sorted(set(target_signals["amounts"]) - set(base_signals["amounts"])),
            "shared": sorted(set(base_signals["amounts"]) & set(target_signals["amounts"])),
        }
        date_diff = {
            "only_in_base": sorted(set(base_signals["dates"]) - set(target_signals["dates"])),
            "only_in_target": sorted(set(target_signals["dates"]) - set(base_signals["dates"])),
        }
        entity_diff = {
            "only_in_base": sorted(set(base_signals["entities"]) - set(target_signals["entities"])),
            "only_in_target": sorted(set(target_signals["entities"]) - set(base_signals["entities"])),
        }

        similarity_pct = round(matcher.ratio() * 100, 1)
        pairwise_results.append(
            {
                "base_document": {"id": base["id"], "name": base["name"], "file_type": base["file_type"]},
                "target_document": {"id": target["id"], "name": target["name"], "file_type": target["file_type"]},
                "similarity_percentage": similarity_pct,
                "unchanged_blocks": unchanged_count,
                "added_count": len(added_items),
                "removed_count": len(removed_items),
                "modified_count": len(modified_items),
                "table_count_change": {"base_tables": base_tables, "target_tables": target_tables},
                "added": added_items[:50],
                "removed": removed_items[:50],
                "modified": modified_items[:50],
                "financial_changes": financial_diff,
                "date_changes": date_diff,
                "entity_changes": entity_diff,
            }
        )

    summary = {
        "documents_compared": [{"id": d["id"], "name": d["name"], "file_type": d["file_type"]} for d in docs_payload],
        "total_added_blocks": total_added,
        "total_removed_blocks": total_removed,
        "total_modified_blocks": total_modified,
        "avg_similarity_percentage": round(
            sum(p["similarity_percentage"] for p in pairwise_results) / max(len(pairwise_results), 1), 1
        ),
    }

    return {
        "summary": summary,
        "diff_details": {"pairwise": pairwise_results},
    }

import re
from typing import Any, Dict, List, Tuple

CATEGORIES = [
    "Business Agreement",
    "Legal Document",
    "Financial Report",
    "Invoice",
    "Research Paper",
    "General Report",
    "Other",
]

CATEGORY_RULES: Dict[str, List[Tuple[str, float]]] = {
    "Business Agreement": [
        (r"\bmaster services agreement\b", 4.0),
        (r"\bservice agreement\b", 3.5),
        (r"\bstatement of work\b", 3.0),
        (r"\bnon-disclosure agreement\b|\bnda\b", 3.5),
        (r"\bconfidentiality\b", 1.5),
        (r"\bindemnification\b|\bindemnify\b", 2.0),
        (r"\blimitation of liability\b|\bliability cap\b", 2.5),
        (r"\bpayment terms\b|\bnet\s+\d+\b", 2.0),
        (r"\btermination\b", 1.5),
        (r"\bgoverning law\b", 2.0),
        (r"\bhereinafter\b|\bwitnesseth\b|\bparties\b", 2.0),
        (r"\beffective date\b", 2.0),
        (r"\bsla\b|\bservice level\b", 1.8),
    ],
    "Legal Document": [
        (r"\baffidavit\b|\bplaintiff\b|\bdefendant\b", 3.5),
        (r"\bpursuant to\b|\bwhereas\b", 2.0),
        (r"\bjurisdiction\b|\barbitration\b", 2.0),
        (r"\bstatute\b|\bregulation\b|\bcompliance\b", 1.8),
        (r"\bcourt\b|\btribunal\b|\bcounsel\b", 2.2),
        (r"\bintellectual property\b|\bwarranty\b", 1.5),
    ],
    "Invoice": [
        (r"\binvoice\s*(number|no\.?|#)\b", 4.5),
        (r"\bbill to\b|\bship to\b", 3.0),
        (r"\bamount due\b|\btotal due\b|\bsubtotal\b", 2.8),
        (r"\bdue date\b", 2.0),
        (r"\bunit price\b|\bqty\b|\bquantity\b", 2.2),
        (r"\btax\b|\bvat\b|\bgst\b", 1.5),
    ],
    "Financial Report": [
        (r"\bbalance sheet\b|\bincome statement\b|\bcash flow\b", 4.0),
        (r"\bfiscal year\b|\bq[1-4]\s+20\d{2}\b|\bfy\s*20\d{2}\b", 3.0),
        (r"\brevenue\b|\bebitda\b|\boperating income\b|\bnet profit\b", 2.8),
        (r"\bassets\b|\bliabilities\b|\bshareholders\b", 2.2),
        (r"\bquarterly report\b|\bannual report\b", 3.0),
        (r"\baudit\b|\bfinancial highlights\b", 2.2),
    ],
    "Research Paper": [
        (r"\babstract\b", 3.0),
        (r"\bmethodology\b|\bexperimental\b|\bdataset\b", 2.5),
        (r"\breferences\b|\bbibliography\b", 2.2),
        (r"\bhypothesis\b|\bresults and discussion\b|\bconclusion\b", 2.0),
        (r"\bdoi:\b|\barxiv\b", 3.5),
    ],
    "General Report": [
        (r"\bexecutive summary\b", 2.5),
        (r"\brecommendations\b|\bfindings\b", 2.0),
        (r"\boverview\b|\bassessment\b|\bstatus report\b", 1.8),
        (r"\bproject\b|\bmilestone\b|\bdeliverables\b", 1.6),
    ],
}


def classify_document(text: str, filename: str = "") -> Tuple[str, float]:
    """Classify document into enterprise categories using weighted domain patterns."""
    sample = f"{filename}\n{text[:18000]}".lower()
    if not sample.strip():
        return "Other", 0.25

    scores: Dict[str, float] = {cat: 0.0 for cat in CATEGORIES}
    for cat, rules in CATEGORY_RULES.items():
        total = 0.0
        for pattern, weight in rules:
            matches = len(re.findall(pattern, sample, flags=re.IGNORECASE))
            if matches:
                total += weight * min(matches, 3) * 0.6 + weight * 0.4
        scores[cat] = total

    best_cat = max(scores, key=lambda k: scores[k])
    best_score = scores[best_cat]
    if best_score < 2.2:
        return "Other", round(max(0.35, min(0.55, best_score / 4.0)), 2)

    total_score = sum(scores.values()) or 1.0
    confidence = min(0.98, max(0.58, (best_score / total_score) * 0.6 + min(best_score / 12.0, 0.4)))
    return best_cat, round(confidence, 2)


def _unique_preserve(items: List[str], limit: int = 25) -> List[str]:
    seen = set()
    out = []
    for item in items:
        cleaned = re.sub(r"\s+", " ", item).strip(" ,;.")
        key = cleaned.lower()
        if cleaned and key not in seen and len(cleaned) >= 2:
            seen.add(key)
            out.append(cleaned)
            if len(out) >= limit:
                break
    return out


def extract_clauses(pages: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Extract numbered or titled clauses/sections with page numbers."""
    clauses: List[Dict[str, Any]] = []
    heading_pat = re.compile(
        r"^(?:(?:Article|Section|Clause)\s+[IVX\d]+(?:\.\d+)*[:.\-\s]+.+|\d+(?:\.\d+){0,2}\.?\s+[A-Z][A-Za-z0-9\s,&/\-]{3,80})$"
    )

    current_clause: Dict[str, Any] | None = None
    for page in pages:
        pnum = page.get("page_number", 1)
        text = page.get("combined_text") or ""
        for raw_line in text.splitlines():
            line = raw_line.strip()
            if not line:
                continue
            clean_heading = line.lstrip("#").strip()
            is_numbered_heading = bool(heading_pat.match(clean_heading))
            is_all_caps_heading = (
                clean_heading.isupper()
                and 5 <= len(clean_heading) <= 75
                and not clean_heading.startswith("[TABLE")
            )
            if is_numbered_heading or is_all_caps_heading:
                if current_clause and current_clause["content"].strip():
                    clauses.append(current_clause)
                current_clause = {
                    "clause_name": clean_heading[:120],
                    "page_number": pnum,
                    "content": "",
                }
            elif current_clause is not None:
                if len(current_clause["content"]) < 2500:
                    current_clause["content"] = (current_clause["content"] + "\n" + line).strip()

    if current_clause and current_clause["content"].strip():
        clauses.append(current_clause)
    return clauses[:80]


def extract_metadata(
    pages: List[Dict[str, Any]],
    raw_file_metadata: Dict[str, Any],
    filename: str,
    category: str,
) -> Dict[str, Any]:
    """Extract grounded metadata from document text and file properties without inventing missing fields."""
    full_text = "\n\n".join(p.get("combined_text", "") for p in pages)
    first_page_text = pages[0].get("combined_text", "") if pages else ""

    # 1. Title
    title = (raw_file_metadata.get("title") or "").strip()
    if not title:
        for line in first_page_text.splitlines():
            cand = line.lstrip("#").strip()
            if 5 <= len(cand) <= 130 and not cand.lower().startswith("page "):
                title = cand
                break
    if not title:
        title = filename.rsplit(".", 1)[0] if filename else "Unknown"

    # 2. Author
    author = (raw_file_metadata.get("author") or "").strip()
    if not author:
        m = re.search(r"(?:Author|Prepared\s+by|Submitted\s+by|Signed\s+by)\s*[:\-]\s*([A-Z][A-Za-z.\s]{2,55})", full_text)
        if m:
            author = m.group(1).strip()
    if not author:
        author = "Unknown"

    # 3. Organization
    org_matches = re.findall(
        r"\b([A-Z][A-Za-z0-9&\.\-\s]{2,50}?\s+(?:Inc\.|LLC|Ltd\.|Corp\.|Corporation|LLP|Technologies|Solutions|Holdings|Partners|Group|GmbH|Pvt\.?\s+Ltd\.?))",
        full_text,
    )
    orgs = _unique_preserve(org_matches, limit=12)
    organization = orgs[0] if orgs else "Unknown"

    # 4. Dates & Contract Dates
    date_patterns = [
        r"\b(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},?\s+\d{4}\b",
        r"\b\d{4}-\d{2}-\d{2}\b",
        r"\b\d{1,2}/\d{1,2}/\d{2,4}\b",
    ]
    all_dates: List[str] = []
    for pat in date_patterns:
        all_dates.extend(re.findall(pat, full_text))
    all_dates = _unique_preserve(all_dates, limit=20)

    contract_date_phrases = re.findall(
        r"(?:Effective\s+Date|Term|Expiration|Renewal|Deadline|Due\s+Date|Payment\s+Terms|Notice\s+Period|Dated\s+as\s+of)[^\n.;]{0,90}",
        full_text,
        flags=re.IGNORECASE,
    )
    contract_dates = _unique_preserve(contract_date_phrases + all_dates[:8], limit=15)

    doc_date = "Unknown"
    eff = re.search(
        r"(?:Effective\s+Date|Date|Dated\s+as\s+of)\s*[:\-]?\s*((?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},?\s+\d{4}|\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}/\d{2,4})",
        full_text,
        flags=re.IGNORECASE,
    )
    if eff:
        doc_date = eff.group(1).strip()
    elif all_dates:
        doc_date = all_dates[0]
    elif raw_file_metadata.get("creationDate") or raw_file_metadata.get("created"):
        raw_d = str(raw_file_metadata.get("creationDate") or raw_file_metadata.get("created"))
        m_d = re.search(r"(20\d{2})[-]?(\d{2})[-]?(\d{2})", raw_d)
        if m_d:
            doc_date = f"{m_d.group(1)}-{m_d.group(2)}-{m_d.group(3)}"

    # 5. Financial amounts
    money_matches = re.findall(
        r"(?:[$€£₹]\s?\d[\d,]*(?:\.\d{1,2})?(?:\s*(?:million|billion|thousand|M|K|USD|EUR|INR|GBP))?|\b(?:USD|EUR|GBP|INR)\s?\d[\d,]*(?:\.\d{1,2})?)",
        full_text,
        flags=re.IGNORECASE,
    )
    pct_matches = re.findall(r"\b\d+(?:\.\d+)?%\s*(?:fee|interest|penalty|discount|margin|growth|tax|late\s+fee|cap)?", full_text, flags=re.IGNORECASE)
    financial_amounts = _unique_preserve(money_matches + [p.strip() for p in pct_matches if len(p.strip()) > 3], limit=25)

    # 6. Parties involved
    parties: List[str] = []
    between_m = re.search(
        r"between\s+([A-Z][A-Za-z0-9&,\.\s\-]{2,70}?)\s*(?:\([^\)]+\))?\s+and\s+([A-Z][A-Za-z0-9&,\.\s\-]{2,70}?)(?:\s*\([^\)]+\))?[,\.\n]",
        full_text,
        flags=re.IGNORECASE,
    )
    if between_m:
        parties.extend([between_m.group(1).strip(), between_m.group(2).strip()])
    for role_m in re.findall(
        r"(?:Client|Vendor|Provider|Supplier|Licensor|Licensee|Customer|Contractor|Company|Party\s+[AB])\s*[:\-]\s*([A-Z][A-Za-z0-9&,\.\s\-]{2,65})",
        full_text,
    ):
        parties.append(role_m.strip())
    if not parties and orgs:
        parties.extend(orgs[:4])
    parties_involved = _unique_preserve(parties, limit=12)

    # 7. People & Emails / References
    people_matches = re.findall(
        r"(?:Name|Signed\s+by|By|Contact|Attn|Representative)\s*[:\-]\s*([A-Z][a-z]+(?:\s+[A-Z][a-z]+){1,2})",
        full_text,
    )
    emails = re.findall(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", full_text)

    clauses = extract_clauses(pages)

    entities = {
        "organizations": orgs,
        "people": _unique_preserve(people_matches, limit=12),
        "dates": all_dates[:15],
        "emails": _unique_preserve(emails, limit=10),
    }

    return {
        "title": title or "Unknown",
        "author": author or "Unknown",
        "organization": organization or "Unknown",
        "document_date": doc_date or "Unknown",
        "document_type": category or "Other",
        "page_count": len(pages),
        "entities": entities,
        "financial_amounts": financial_amounts,
        "contract_dates": contract_dates,
        "parties_involved": parties_involved,
        "clauses": clauses,
        "raw_file_metadata": raw_file_metadata or {},
    }

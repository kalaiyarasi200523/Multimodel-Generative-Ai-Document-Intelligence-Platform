"""Generate realistic multimodal sample documents (PDF, Scanned PDF, DOCX, XLSX, PNG, and 3-Version Agreements) for testing."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import openpyxl
from docx import Document as DocxDoc
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


OUT_DIR = Path(__file__).resolve().parent


def create_financial_pdf():
    path = OUT_DIR / "Q4_2025_Financial_Report.pdf"
    doc = SimpleDocTemplate(str(path), pagesize=letter, title="Q4 2025 Financial Report", author="Apex Holdings Finance")
    styles = getSampleStyleSheet()
    story = [
        Paragraph("Apex Holdings Inc. - Q4 2025 Financial Report", styles["Title"]),
        Spacer(1, 12),
        Paragraph("Effective Date: January 15, 2026 | Prepared by: Elena Vance, CFO", styles["Normal"]),
        Spacer(1, 10),
        Paragraph(
            "1. Executive Financial Summary: Apex Holdings Inc. recorded total Q4 2025 revenue of $48,500,000, "
            "representing a 19.4% year-over-year increase compared to Q4 2024 ($40,620,000). "
            "Operating income reached $11,240,000 with an EBITDA margin of 26.8%. "
            "Cloud AI Infrastructure contributed $29,100,000 while Enterprise Document Services generated $19,400,000.",
            styles["Normal"],
        ),
        Spacer(1, 14),
        Paragraph("2. Segment Revenue Breakdown (USD)", styles["Heading2"]),
        Spacer(1, 6),
    ]
    data = [
        ["Business Segment", "Q4 2024", "Q4 2025", "YoY Growth"],
        ["Cloud AI Infrastructure", "$23,400,000", "$29,100,000", "24.4%"],
        ["Enterprise Document Services", "$17,220,000", "$19,400,000", "12.7%"],
        ["Total Revenue", "$40,620,000", "$48,500,000", "19.4%"],
    ]
    tbl = Table(data, colWidths=[190, 100, 100, 90])
    tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E293B")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(tbl)
    doc.build(story)
    return path


def create_scanned_invoice_image_and_pdf():
    img_path = OUT_DIR / "Scanned_Vendor_Invoice.png"
    img = Image.new("RGB", (1300, 920), color=(250, 251, 252))
    draw = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 26)
    except Exception:
        try:
            font = ImageFont.load_default(size=24)
        except Exception:
            font = ImageFont.load_default()
    lines = [
        "INVOICE NUMBER: INV-2026-0842",
        "VENDOR: Nimbus Cloud Security LLC",
        "BILL TO: Apex Holdings Inc.",
        "INVOICE DATE: 2026-02-10",
        "DUE DATE: 2026-03-12 (Net 30)",
        "------------------------------------------------------------",
        "ITEM: Annual Zero-Trust Gateway License   QTY: 1   TOTAL: $36,000.00",
        "ITEM: Priority Incident Response Retainer  QTY: 1   TOTAL: $12,500.00",
        "------------------------------------------------------------",
        "SUBTOTAL: $48,500.00",
        "TAX (0% Exempt): $0.00",
        "TOTAL AMOUNT DUE: $48,500.00 USD",
    ]
    y = 70
    for ln in lines:
        draw.text((80, y), ln, fill=(15, 23, 42), font=font)
        y += 62
    img.save(img_path)

    # Create a scanned-only PDF (embedding only image, no text layer)
    pdf_path = OUT_DIR / "Scanned_Invoice_Copy.pdf"
    img.save(pdf_path, "PDF", resolution=150.0)
    return img_path, pdf_path


def create_budget_xlsx():
    path = OUT_DIR / "FY2026_Department_Budget.xlsx"
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Budget_Summary"
    ws.append(["Department", "Q1_Allocation_USD", "Q2_Allocation_USD", "Headcount", "Owner"])
    ws.append(["AI Engineering", 420000, 465000, 18, "Dr. Priya Nair"])
    ws.append(["Legal & Compliance", 185000, 190000, 7, "Marcus Sterling"])
    ws.append(["Enterprise Sales", 310000, 340000, 14, "Claire Bennett"])

    ws2 = wb.create_sheet("Vendor_Contracts")
    ws2.append(["Vendor", "Contract_Value_USD", "Renewal_Date", "Payment_Terms"])
    ws2.append(["Nimbus Cloud Security LLC", 48500, "2027-02-10", "Net 30"])
    ws2.append(["DataVault Storage Corp.", 92000, "2026-11-30", "Net 45"])
    wb.save(path)
    return path


def create_three_agreement_versions():
    # Version 1 (DOCX)
    v1_path = OUT_DIR / "Master_Services_Agreement_V1.docx"
    d1 = DocxDoc()
    d1.core_properties.title = "Master Services Agreement - Version 1"
    d1.core_properties.author = "Legal Ops Team"
    d1.add_heading("Master Services Agreement (Version 1)", level=1)
    d1.add_paragraph("Effective Date: January 1, 2026. This Agreement is entered into between Apex Holdings Inc. (Client) and Orion Analytics Corp. (Provider).")
    d1.add_heading("1. Scope of Services", level=2)
    d1.add_paragraph("Provider shall deliver the Enterprise Document Intelligence Platform deployment and 24/7 monitoring services by March 31, 2026.")
    d1.add_heading("2. Fees and Payment Terms", level=2)
    d1.add_paragraph("Client shall pay Provider an annual fee of $120,000 USD. Invoices are payable within Net 30 calendar days. Late payments accrue 1.5% monthly interest.")
    d1.add_heading("3. Limitation of Liability", level=2)
    d1.add_paragraph("Each party's aggregate liability under this Agreement shall not exceed $250,000 USD.")
    d1.add_heading("4. Termination Notice", level=2)
    d1.add_paragraph("Either party may terminate this Agreement for convenience upon 60 days prior written notice.")
    d1.add_heading("5. Confidentiality", level=2)
    d1.add_paragraph("Both parties shall maintain strict confidentiality of all proprietary data for 3 years following expiration.")
    d1.add_heading("6. Governing Law", level=2)
    d1.add_paragraph("This Agreement shall be governed by the laws of the State of Delaware.")
    d1.save(v1_path)

    # Version 2 (DOCX) - modified fees, liability, payment terms, governing law
    v2_path = OUT_DIR / "Master_Services_Agreement_V2.docx"
    d2 = DocxDoc()
    d2.core_properties.title = "Master Services Agreement - Version 2"
    d2.core_properties.author = "Legal Ops Team"
    d2.add_heading("Master Services Agreement (Version 2)", level=1)
    d2.add_paragraph("Effective Date: January 15, 2026. This Agreement is entered into between Apex Holdings Inc. (Client) and Orion Analytics Corp. (Provider).")
    d2.add_heading("1. Scope of Services", level=2)
    d2.add_paragraph("Provider shall deliver the Enterprise Document Intelligence Platform deployment, OCR module, and 24/7 monitoring services by April 15, 2026.")
    d2.add_heading("2. Fees and Payment Terms", level=2)
    d2.add_paragraph("Client shall pay Provider an annual fee of $145,000 USD. Invoices are payable within Net 45 calendar days. Late payments accrue 1.5% monthly interest.")
    d2.add_heading("3. Limitation of Liability", level=2)
    d2.add_paragraph("Each party's aggregate liability under this Agreement shall not exceed $150,000 USD.")
    d2.add_heading("4. Termination Notice", level=2)
    d2.add_paragraph("Either party may terminate this Agreement for convenience upon 30 days prior written notice.")
    d2.add_heading("5. Confidentiality", level=2)
    d2.add_paragraph("Both parties shall maintain strict confidentiality of all proprietary data for 3 years following expiration.")
    d2.add_heading("6. Governing Law", level=2)
    d2.add_paragraph("This Agreement shall be governed by the laws of the State of New York.")
    d2.save(v2_path)

    # Version 3 (PDF) - omits Confidentiality clause, changes fees/payment/polarity
    v3_path = OUT_DIR / "Master_Services_Agreement_V3.pdf"
    doc = SimpleDocTemplate(str(v3_path), pagesize=letter, title="Master Services Agreement - Version 3", author="External Counsel")
    styles = getSampleStyleSheet()
    story = [
        Paragraph("Master Services Agreement (Version 3)", styles["Title"]),
        Spacer(1, 8),
        Paragraph("Effective Date: February 1, 2026. This Agreement is entered into between Apex Holdings Inc. (Client) and Orion Analytics Corp. (Provider).", styles["Normal"]),
        Spacer(1, 8),
        Paragraph("1. Scope of Services", styles["Heading2"]),
        Paragraph("Provider shall deliver the Enterprise Document Intelligence Platform deployment, OCR module, and SLA reporting by April 30, 2026.", styles["Normal"]),
        Paragraph("2. Fees and Payment Terms", styles["Heading2"]),
        Paragraph("Client shall pay Provider an annual fee of $165,000 USD. Invoices are payable within Net 15 calendar days. Provider may suspend access immediately upon overdue balance.", styles["Normal"]),
        Paragraph("3. Limitation of Liability", styles["Heading2"]),
        Paragraph("Provider shall have no liability for indirect or consequential damages, and aggregate liability shall not exceed $100,000 USD.", styles["Normal"]),
        Paragraph("4. Termination Notice", styles["Heading2"]),
        Paragraph("Client may not terminate for convenience during the initial 12-month term; Provider may terminate upon 15 days written notice.", styles["Normal"]),
        Paragraph("6. Governing Law", styles["Heading2"]),
        Paragraph("This Agreement shall be governed by the laws of the State of California.", styles["Normal"]),
    ]
    doc.build(story)
    return v1_path, v2_path, v3_path


def generate_all():
    create_financial_pdf()
    create_scanned_invoice_image_and_pdf()
    create_budget_xlsx()
    create_three_agreement_versions()
    print(f"Sample multimodal documents created in {OUT_DIR}")


if __name__ == "__main__":
    generate_all()

import os
import re
from pathlib import Path
import fitz
import pdfplumber

METRIC_PATTERNS = {
    "revenue": [r"revenue from operations", r"total revenue", r"revenue"],
    "profit_after_tax": [r"profit for the year", r"profit after tax", r" PAT\b"],
    "total_assets": [r"total assets"],
    "total_borrowings": [r"total borrowings", r"borrowings"],
    "total_liabilities": [r"total liabilities"],
    "operating_profit": [r"operating profit", r"EBIT\b"],
}

def _ocr_page(page):
    try:
        import pytesseract
        from PIL import Image
        import io
        pix = page.get_pixmap(matrix=fitz.Matrix(2, 2))
        image = Image.open(io.BytesIO(pix.tobytes("png")))
        return pytesseract.image_to_string(image)
    except Exception:
        return ""

def extract_pdf(path: str, enable_ocr: bool = False):
    doc = fitz.open(path)
    pages = []
    for index, page in enumerate(doc, start=1):
        text = page.get_text("text") or ""
        if enable_ocr and len(text.strip()) < 30:
            text = _ocr_page(page) or text
        pages.append({"page_number": index, "content": text.strip()})
    # Add extracted table text as supplemental page content when available.
    try:
        with pdfplumber.open(path) as pdf:
            for index, page in enumerate(pdf.pages, start=1):
                tables = page.extract_tables() or []
                table_lines = []
                for table in tables:
                    for row in table:
                        cells = [str(cell).strip() for cell in (row or []) if cell is not None and str(cell).strip()]
                        if cells:
                            table_lines.append(" | ".join(cells))
                if table_lines and index <= len(pages):
                    pages[index - 1]["content"] += "\n\n[EXTRACTED TABLES]\n" + "\n".join(table_lines)
    except Exception:
        pass
    return pages

def extract_metrics(pages):
    results = []
    for page in pages:
        lines = [line.strip() for line in page["content"].splitlines() if line.strip()]
        for line in lines:
            lower = line.lower()
            for metric, patterns in METRIC_PATTERNS.items():
                if any(re.search(pattern, lower, re.I) for pattern in patterns):
                    numbers = re.findall(r"(?<![A-Za-z])(?:₹|Rs\.?|INR)?\s*\(?-?\d[\d,]*(?:\.\d+)?\)?", line)
                    if numbers:
                        value = numbers[-1].strip()
                        numeric = None
                        cleaned = value.replace("₹", "").replace("Rs.", "").replace("Rs", "").replace("INR", "").replace(",", "").replace("(", "-").replace(")", "").strip()
                        try:
                            numeric = float(cleaned)
                        except ValueError:
                            pass
                        results.append({
                            "metric_name": metric,
                            "value_text": value,
                            "numeric_value": numeric,
                            "page_number": page["page_number"],
                            "source_text": line[:1500],
                        })
                        break
    # Avoid duplicate exact rows on the same page.
    unique = {}
    for item in results:
        key = (item["metric_name"], item["value_text"], item["page_number"])
        unique[key] = item
    return list(unique.values())

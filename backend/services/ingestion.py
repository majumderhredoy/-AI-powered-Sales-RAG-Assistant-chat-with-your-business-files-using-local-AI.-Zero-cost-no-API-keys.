import os
import logging
from pathlib import Path
from typing import List, Dict, Any

import pandas as pd
from pypdf import PdfReader
from docx import Document

# Setup logger
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Supported file types
SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".txt", ".csv", ".xlsx", ".xls"}


def parse_pdf(file_path: str) -> str:
    """Extract text from PDF files."""
    try:
        reader = PdfReader(file_path)
        text = ""
        for page_num, page in enumerate(reader.pages):
            page_text = page.extract_text()
            if page_text:
                text += f"\n[Page {page_num + 1}]\n{page_text}"
        logger.info(f"PDF parsed: {file_path} — {len(reader.pages)} pages")
        return text.strip()
    except Exception as e:
        logger.error(f"Error parsing PDF {file_path}: {e}")
        return ""


def parse_docx(file_path: str) -> str:
    """Extract text from Word documents."""
    try:
        doc = Document(file_path)
        text = ""
        for para in doc.paragraphs:
            if para.text.strip():
                text += para.text + "\n"
        # Also extract tables from DOCX
        for table in doc.tables:
            for row in table.rows:
                row_text = " | ".join(
                    cell.text.strip() for cell in row.cells if cell.text.strip()
                )
                if row_text:
                    text += row_text + "\n"
        logger.info(f"DOCX parsed: {file_path}")
        return text.strip()
    except Exception as e:
        logger.error(f"Error parsing DOCX {file_path}: {e}")
        return ""


def parse_txt(file_path: str) -> str:
    """Extract text from TXT files."""
    try:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            text = f.read()
        logger.info(f"TXT parsed: {file_path}")
        return text.strip()
    except Exception as e:
        logger.error(f"Error parsing TXT {file_path}: {e}")
        return ""


def parse_csv(file_path: str) -> str:
    """Extract text from CSV files."""
    try:
        df = pd.read_csv(file_path, encoding="utf-8", encoding_errors="replace")
        # Convert dataframe to readable text
        text = f"CSV File: {Path(file_path).name}\n"
        text += f"Columns: {', '.join(df.columns.tolist())}\n"
        text += f"Total Rows: {len(df)}\n\n"
        text += df.to_string(index=False)
        logger.info(f"CSV parsed: {file_path} — {len(df)} rows")
        return text.strip()
    except Exception as e:
        logger.error(f"Error parsing CSV {file_path}: {e}")
        return ""


def parse_excel(file_path: str) -> str:
    """Extract text from Excel files."""
    try:
        excel_file = pd.ExcelFile(file_path)
        text = f"Excel File: {Path(file_path).name}\n"
        # Read all sheets
        for sheet_name in excel_file.sheet_names:
            df = pd.read_excel(file_path, sheet_name=sheet_name)
            text += f"\n--- Sheet: {sheet_name} ---\n"
            text += f"Columns: {', '.join(df.columns.astype(str).tolist())}\n"
            text += f"Total Rows: {len(df)}\n\n"
            text += df.to_string(index=False)
            text += "\n"
        logger.info(f"Excel parsed: {file_path}")
        return text.strip()
    except Exception as e:
        logger.error(f"Error parsing Excel {file_path}: {e}")
        return ""


def parse_document(file_path: str) -> Dict[str, Any]:
    """
    Main parser function — detects file type and parses accordingly.
    Returns a dictionary with file info and extracted text.
    """
    path = Path(file_path)

    if not path.exists():
        logger.error(f"File not found: {file_path}")
        return {}

    extension = path.suffix.lower()

    if extension not in SUPPORTED_EXTENSIONS:
        logger.warning(f"Unsupported file type: {extension}")
        return {}

    # Parse based on file type
    if extension == ".pdf":
        text = parse_pdf(file_path)
    elif extension == ".docx":
        text = parse_docx(file_path)
    elif extension == ".txt":
        text = parse_txt(file_path)
    elif extension == ".csv":
        text = parse_csv(file_path)
    elif extension in {".xlsx", ".xls"}:
        text = parse_excel(file_path)
    else:
        text = ""

    if not text:
        logger.warning(f"No text extracted from: {file_path}")
        return {}

    return {
        "file_name": path.name,
        "file_path": str(path.absolute()),
        "file_type": extension,
        "file_size_kb": round(path.stat().st_size / 1024, 2),
        "text": text,
        "char_count": len(text),
        "word_count": len(text.split()),
    }


def parse_folder(folder_path: str) -> List[Dict[str, Any]]:
    """
    Parse all supported files in a folder.
    Perfect for bulk ingestion!
    """
    folder = Path(folder_path)
    results = []

    if not folder.exists():
        logger.error(f"Folder not found: {folder_path}")
        return results

    files = [f for f in folder.iterdir() if f.suffix.lower() in SUPPORTED_EXTENSIONS]
    logger.info(f"Found {len(files)} supported files in {folder_path}")

    for file in files:
        logger.info(f"Parsing: {file.name}")
        result = parse_document(str(file))
        if result:
            results.append(result)

    logger.info(f"Successfully parsed {len(results)} files")
    return results
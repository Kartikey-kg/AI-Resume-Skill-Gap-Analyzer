"""Extract text from bounded, text-based PDF and DOCX uploads in memory."""
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile
from pypdf import PdfReader
from docx import Document

MAX_TEXT = 150_000

def extract_text(stream, filename):
    """Reject unsupported, encrypted, oversized or unreadable documents."""
    suffix = Path(filename).suffix.lower()
    try:
        stream.seek(0)
        if suffix == '.pdf':
            if stream.read(5) != b'%PDF-':
                raise ValueError('Invalid PDF signature.')
            stream.seek(0)
            reader = PdfReader(stream)
            if reader.is_encrypted or len(reader.pages) > 50:
                raise ValueError('Encrypted PDFs and PDFs over 50 pages are unsupported.')
            parts = [page.extract_text() or '' for page in reader.pages]
        elif suffix == '.docx':
            payload = stream.read()
            with ZipFile(BytesIO(payload)) as archive:
                entries = archive.infolist()
                if len(entries) > 1000 or sum(i.file_size for i in entries) > 25_000_000:
                    raise ValueError('DOCX expanded content is too large.')
                if 'word/document.xml' not in archive.namelist():
                    raise ValueError('Invalid DOCX document.')
            doc = Document(BytesIO(payload))
            parts = [p.text for p in doc.paragraphs]
            parts.extend(cell.text for table in doc.tables for row in table.rows for cell in row.cells)
        else:
            raise ValueError('Only PDF and DOCX files are supported.')
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError('Unable to read the document. Upload a valid PDF or DOCX.') from exc
    text = '\n'.join(parts).strip()
    if not text or not any(c.isalnum() for c in text):
        raise ValueError('No readable text found. Scanned resumes require OCR first.')
    if len(text) > MAX_TEXT:
        raise ValueError('Document text is too long.')
    return text

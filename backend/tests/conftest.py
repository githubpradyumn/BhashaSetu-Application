import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'eval'))
import pytest
import config
import citations
@pytest.fixture(autouse=True)
def isolated_data(tmp_path, monkeypatch):
    pdfs = tmp_path / 'pdfs'; pdfs.mkdir()
    monkeypatch.setattr(config, 'PDF_DIR', pdfs)
    monkeypatch.setattr(config, 'BM25_INDEX_PATH', str(tmp_path / 'index.json'))
    monkeypatch.setattr(config, 'CHROMA_DB_DIR', str(tmp_path / 'chroma'))
    monkeypatch.setattr(citations, 'PDF_DIR', pdfs)
    monkeypatch.setattr(config, 'MODE', 'offline')
@pytest.fixture
def pdf_bytes():
    import io
    from reportlab.pdfgen.canvas import Canvas
    def create(text='The library opens at nine. Students may borrow three books.', pages=1):
        buffer = io.BytesIO(); canvas = Canvas(buffer)
        for _ in range(pages):
            canvas.drawString(50, 750, text); canvas.showPage()
        canvas.save()
        return buffer.getvalue()
    return create

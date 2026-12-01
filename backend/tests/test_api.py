from fastapi.testclient import TestClient
from pypdf import PdfWriter
import io
import config
import api
def test_complete_offline_lifecycle(pdf_bytes):
    with TestClient(api.app) as client:
        assert client.get('/api/health').json()['status'] == 'ok'
        assert client.post('/api/query', json={'question':'books','mode':'offline'}).status_code == 404
        payload = pdf_bytes()
        assert client.post('/api/upload', files=[('files',('library.pdf',payload,'application/pdf'))]).status_code == 200
        duplicate = client.post('/api/upload', files=[('files',('copy.pdf',payload,'application/pdf'))]).json()
        assert duplicate['duplicates'] == ['library.pdf']
        assert client.post('/api/query', json={'question':'books','mode':'offline'}).status_code == 409
        assert client.post('/api/index?mode=offline').json()['files_indexed'] == 1
        result = client.post('/api/query', json={'question':'books','mode':'offline'}).json()
        assert result['mode'] == 'offline' and result['sources'][0]['page'] == 1
        assert 'audio_url' not in result
        assert result['sources'][0]['text'] and result['citation_validation']['valid']
        assert client.get('/api/documents/library.pdf').headers['content-type'] == 'application/pdf'
        assert client.post('/api/query', json={'question':'zzzzzz','mode':'offline'}).json()['abstained']
        assert client.delete('/api/documents/library.pdf').status_code == 200
        assert client.get('/api/documents').json()['documents'] == []

def test_text_only_api_contract():
    with TestClient(api.app) as client:
        fields = client.get('/openapi.json').json()['components']['schemas']['QueryRequest']['properties']
        assert 'voice' not in fields and 'voice_lang' not in fields
        assert 'tts_configured' not in client.get('/api/health').json()
        assert not hasattr(config, 'AUDIO_DIR')
        assert not any(getattr(route, 'path', None) == '/audio' for route in api.app.routes)
        assert client.get('/audio/removed.wav').status_code == 404
def test_validation(pdf_bytes, monkeypatch):
    with TestClient(api.app) as client:
        # Multipart parsing strips legacy browser Windows paths to a basename.
        # The path guard itself must still reject an unstripped Windows path.
        import pytest
        from fastapi import HTTPException
        with pytest.raises(HTTPException): api.safe_name('C:\\x.pdf')
        for name in ['../x.pdf','CON.pdf','x.txt']:
            assert client.post('/api/upload', files={'files':(name,pdf_bytes())}).status_code == 400
        for content in [b'not a PDF', b'%PDF-corrupt']:
            assert client.post('/api/upload', files={'files':('x.pdf',content)}).status_code == 400
        writer = PdfWriter(); writer.add_blank_page(100,100)
        b = io.BytesIO(); writer.write(b)
        assert client.post('/api/upload', files={'files':('scan.pdf',b.getvalue())}).status_code == 400
        writer.encrypt('secret'); b = io.BytesIO(); writer.write(b)
        assert client.post('/api/upload', files={'files':('locked.pdf',b.getvalue())}).status_code == 400
        assert client.post('/api/query', json={'question':' '}).status_code == 400
        assert client.post('/api/query', json={'question':'x','mode':'bad'}).status_code == 422
        monkeypatch.setattr(config, 'MAX_UPLOAD_BYTES', 10)
        assert client.post('/api/upload', files={'files':('big.pdf',pdf_bytes())}).status_code == 413
def test_batch_validation_no_partial_upload(pdf_bytes):
    with TestClient(api.app) as client:
        response = client.post('/api/upload', files=[('files',('ok.pdf',pdf_bytes())),('files',('bad.pdf',b'invalid'))])
        assert response.status_code == 400
        assert client.get('/api/documents').json()['documents'] == []

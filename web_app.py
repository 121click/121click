from __future__ import annotations

import html
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse
import cgi

from src.trade_doc_system import TradeDocumentService
from src.trade_doc_system.text_extraction import guess_mime_type

service = TradeDocumentService()


def _html_page(title: str, body: str) -> bytes:
    return f"""<!doctype html>
<html lang='ko'>
<head><meta charset='utf-8'><title>{html.escape(title)}</title></head>
<body>
<h1>{html.escape(title)}</h1>
{body}
</body>
</html>""".encode("utf-8")


class AppHandler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        if parsed.path == "/":
            self._render_home()
            return
        if parsed.path == "/document":
            self._render_document(parsed.query)
            return
        if parsed.path == "/search":
            self._render_search(parsed.query)
            return

        self.send_response(404)
        self.end_headers()
        self.wfile.write(b"not found")

    def do_POST(self) -> None:  # noqa: N802
        if self.path != "/upload":
            self.send_response(404)
            self.end_headers()
            self.wfile.write(b"not found")
            return

        form = cgi.FieldStorage(fp=self.rfile, headers=self.headers, environ={"REQUEST_METHOD": "POST"})
        file_item = form["file"] if "file" in form else None
        if file_item is None or not file_item.file:
            self._redirect("/")
            return

        file_name = Path(file_item.filename or "upload.bin").name
        content = file_item.file.read()
        mime_type = file_item.type or guess_mime_type(file_name)
        ocr_text_override = form.getvalue("ocr_text")
        if ocr_text_override == "":
            ocr_text_override = None

        result = service.ingest_file(file_name=file_name, content=content, mime_type=mime_type, ocr_text=ocr_text_override)
        self._redirect(f"/document?id={result['document_id']}")

    def _render_home(self) -> None:
        docs = service.storage.list_documents(limit=30)
        rows = "".join(
            f"<tr><td>{d['id']}</td><td><a href='/document?id={d['id']}'>{html.escape(d['source_file_name'])}</a></td><td>{html.escape(d['doc_type'] or '')}</td><td>{html.escape(d['created_at'])}</td></tr>"
            for d in docs
        )
        body = f"""
<form action='/upload' method='post' enctype='multipart/form-data'>
  <p><input type='file' name='file' required></p>
  <p>OCR 텍스트 직접입력(선택):<br><textarea name='ocr_text' rows='6' cols='100'></textarea></p>
  <p><button type='submit'>업로드</button></p>
</form>
<hr>
<form action='/search' method='get'>
  <p>EXXELIA P/N 검색: <input type='text' name='pn' required> <button type='submit'>검색</button></p>
</form>
<hr>
<h2>최근 문서</h2>
<table border='1' cellpadding='6'><tr><th>ID</th><th>파일명</th><th>문서유형</th><th>생성시각</th></tr>{rows}</table>
"""
        self._send_html(_html_page("무역 문서 업로드/검색", body))

    def _render_document(self, query: str) -> None:
        params = parse_qs(query)
        doc_id = int(params.get("id", ["0"])[0])
        doc = service.storage.get_document(doc_id)
        if not doc:
            self._send_html(_html_page("문서 조회", "<p>문서를 찾을 수 없습니다.</p>"))
            return

        entities = service.storage.get_entities_for_document(doc_id)
        entity_rows = "".join(
            f"<tr><td>{html.escape(e['entity_type'])}</td><td>{html.escape(e['entity_value'])}</td></tr>" for e in entities
        )
        body = f"""
<p><a href='/'>홈으로</a></p>
<ul>
<li>ID: {doc['id']}</li>
<li>파일명: {html.escape(doc['source_file_name'])}</li>
<li>원본경로: {html.escape(doc['storage_path'])}</li>
<li>문서유형: {html.escape(doc['doc_type'] or '')}</li>
<li>벤더: {html.escape(doc['vendor_name'] or '')}</li>
<li>신뢰도: {doc['extraction_confidence']}</li>
<li>필수항목 추출값: <pre>{html.escape(doc['required_fields_json'])}</pre></li>
<li>필수항목 누락번호: <pre>{html.escape(doc['missing_required_json'])}</pre></li>
</ul>
<h3>엔티티</h3>
<table border='1' cellpadding='6'><tr><th>Entity Type</th><th>Value</th></tr>{entity_rows}</table>
<h3>OCR 텍스트</h3>
<pre>{html.escape(doc['ocr_text'])}</pre>
"""
        self._send_html(_html_page(f"문서 상세 #{doc_id}", body))

    def _render_search(self, query: str) -> None:
        pn = parse_qs(query).get("pn", [""])[0]
        result = service.search_exxelia_by_pn(pn)
        body = f"""
<p><a href='/'>홈으로</a></p>
<h2>P/N 검색 결과: {html.escape(pn)}</h2>
<pre>{html.escape(json.dumps(result, ensure_ascii=False, indent=2))}</pre>
"""
        self._send_html(_html_page("P/N 검색", body))

    def _send_html(self, payload: bytes) -> None:
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def _redirect(self, location: str) -> None:
        self.send_response(303)
        self.send_header("Location", location)
        self.end_headers()


def run(host: str = "0.0.0.0", port: int = 8000) -> None:
    server = ThreadingHTTPServer((host, port), AppHandler)
    print(f"Server running at http://{host}:{port}")
    server.serve_forever()


if __name__ == "__main__":
    run()

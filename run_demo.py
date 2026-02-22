from src.trade_doc_system import TradeDocumentService

service = TradeDocumentService()

service.ingest(
    file_name="exxelia_coc.pdf",
    content=b"dummy-coc",
    mime_type="application/pdf",
    ocr_text="EXXELIA Certificate of Conformity P/N: AB-2024",
)

service.ingest(
    file_name="exxelia_import.pdf",
    content=b"dummy-import",
    mime_type="application/pdf",
    ocr_text="수입수리내역서 EXXELIA P/N: AB-2024",
)

print(service.search_exxelia_by_pn("AB-2024"))

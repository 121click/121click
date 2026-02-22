import json
import tempfile
import unittest
from pathlib import Path

from src.trade_doc_system import TradeDocumentService


class TradeDocumentServiceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.service = TradeDocumentService(db_path=str(root / "db.sqlite3"), origin_dir=str(root / "origins"), confidence_threshold=0.8)

    def tearDown(self):
        self.tmp.cleanup()

    def test_hybrid_fallback_runs_for_low_confidence(self):
        text = "This document from EXXELIA has part number: abc-1234 and certificate of conformity"
        result = self.service.ingest("coc.pdf", b"pdf-bytes", "application/pdf", text)
        self.assertEqual(result["mode"], "hybrid")
        self.assertEqual(result["entities"].get("vendor_name"), "EXXELIA")
        self.assertEqual(result["entities"].get("product_pn"), "ABC-1234")

    def test_exxelia_linking_between_import_and_coc(self):
        coc_text = "EXXELIA COC P/N: ZX-99"
        imp_text = "수입수리내역서 EXXELIA P/N: ZX-99"
        self.service.ingest("coc.pdf", b"coc", "application/pdf", coc_text)
        imp = self.service.ingest("import.pdf", b"import", "application/pdf", imp_text)

        links = self.service.storage.get_links_for_document(imp["document_id"])
        self.assertTrue(len(links) >= 1)
        self.assertTrue(any(float(row["score"]) >= 0.9 for row in links))

        search = self.service.search_exxelia_by_pn("zx-99")
        self.assertEqual(search["count"], 2)
        self.assertEqual(len(search["coc"]), 1)
        self.assertEqual(len(search["import_clearance_statement"]), 1)

    def test_doc_type_distinction_between_coc_and_import_clearance_statement(self):
        coc = self.service.ingest("only-coc.pdf", b"coc2", "application/pdf", "EXXELIA certificate of conformity P/N: AB-77")
        imp = self.service.ingest("only-import.pdf", b"imp2", "application/pdf", "유니패스 수입수리내역서 EXXELIA P/N: AB-78")
        self.assertEqual(coc["entities"].get("doc_type"), "coc")
        self.assertEqual(imp["entities"].get("doc_type"), "import_clearance_statement")

    def test_required_import_items_are_extracted_and_saved(self):
        text = """
        수입수리내역서
        1 신고번호 22356-26-169325M
        2 신고일 2026/02/21
        4 B/L(AWB) 번호 1396518012
        6 입항일 2026/02/21
        8 반입일 2026/02/21
        33 품명 CAPACITORS
        35 수량 30
        36 단가 147.5
        37 금액 4,425
        38 세번부호 8532.29-0000
        39 과세가격 5,253
        """
        result = self.service.ingest("import_full.png", b"img", "image/png", text)
        self.assertEqual(result["missing_required_fields"], [])
        self.assertIn("import_field_1_declaration_number", result["required_fields"])
        self.assertEqual(result["required_fields"]["import_field_38_hs_code"], "8532.29-0000")

        rows = self.service.storage.find_documents_by_entity(
            "import_field_1_declaration_number", "22356-26-169325M".replace(" ", "")
        )
        self.assertEqual(len(rows), 1)


    def test_pdf_ingest_uses_embedded_text_layer(self):
        pdf_text = """%PDF-1.4
1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj
2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj
3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 300 300] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >> endobj
4 0 obj << /Length 140 >> stream
BT
/F1 12 Tf
72 250 Td
(import declaration) Tj
0 -20 Td
(1 declaration number 22356-26-169325M) Tj
ET
endstream endobj
5 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj
trailer << /Root 1 0 R /Size 6 >>
%%EOF"""
        pdf_bytes = pdf_text.encode("latin-1", errors="ignore")
        result = self.service.ingest_file("import.pdf", pdf_bytes, "application/pdf")
        self.assertEqual(result["entities"].get("doc_type"), "import_clearance_statement")
        self.assertIn("1", result["missing_required_fields"])


if __name__ == "__main__":
    unittest.main()

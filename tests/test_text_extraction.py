import unittest

from src.trade_doc_system.text_extraction import extract_text


class TextExtractionTests(unittest.TestCase):
    def test_pdf_text_layer_is_extracted(self):
        pdf_bytes = b"""%PDF-1.4
1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj
2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj
3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 300 300] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >> endobj
4 0 obj << /Length 110 >> stream
BT
/F1 12 Tf
72 250 Td
(\354\210\230\354\236\205\354\210\230\353\246\254\353\202\264\354\227\255\354\204\234) Tj
0 -20 Td
(1 \354\213\240\352\263\240\353\262\210\355\230\270 22356-26-169325M) Tj
ET
endstream endobj
5 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj
xref
0 6
0000000000 65535 f
trailer << /Root 1 0 R /Size 6 >>
startxref
0
%%EOF"""
        text = extract_text(pdf_bytes, "import.pdf", "application/pdf")
        self.assertIn("22356-26-169325M", text)


if __name__ == "__main__":
    unittest.main()

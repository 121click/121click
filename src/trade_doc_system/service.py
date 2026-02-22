from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict

from .pipeline import (
    RuleBasedCPUExtractor,
    StubLLMExtractor,
    extract_required_import_fields,
    normalize_entities,
)
from .storage import Storage
from .text_extraction import extract_text


class TradeDocumentService:

    def ingest_file(self, file_name: str, content: bytes, mime_type: str | None = None, ocr_text: str | None = None) -> Dict:
        resolved_mime = mime_type or "application/octet-stream"
        resolved_text = ocr_text if ocr_text is not None else extract_text(content, file_name, resolved_mime)
        return self.ingest(file_name=file_name, content=content, mime_type=resolved_mime, ocr_text=resolved_text)

    def __init__(self, db_path: str = "data/trade_docs.db", origin_dir: str = "data/originals", confidence_threshold: float = 0.7) -> None:
        self.storage = Storage(db_path)
        self.cpu_extractor = RuleBasedCPUExtractor()
        self.llm_extractor = StubLLMExtractor()
        self.confidence_threshold = confidence_threshold
        self.origin_dir = Path(origin_dir)
        self.origin_dir.mkdir(parents=True, exist_ok=True)

    def ingest(self, file_name: str, content: bytes, mime_type: str, ocr_text: str) -> Dict:
        sha = hashlib.sha256(content).hexdigest()
        stored = self.origin_dir / f"{sha}_{file_name}"
        stored.write_bytes(content)

        cpu = self.cpu_extractor.extract(ocr_text)
        entities = dict(cpu.entities)
        mode = cpu.mode
        confidence = cpu.confidence

        if confidence < self.confidence_threshold:
            llm_entities = self.llm_extractor.extract(ocr_text)
            entities.update({k: v for k, v in llm_entities.items() if v})
            mode = "hybrid"
            confidence = min(1.0, confidence + 0.2)

        required_fields: Dict[str, str] = {}
        missing_required: list[str] = []
        if entities.get("doc_type") == "import_clearance_statement":
            required_fields, missing_required = extract_required_import_fields(ocr_text)
            entities.update(required_fields)

        payload = {
            "source_file_name": file_name,
            "storage_path": str(stored),
            "sha256": sha,
            "mime_type": mime_type,
            "vendor_name": entities.get("vendor_name"),
            "doc_type": entities.get("doc_type"),
            "issue_date": entities.get("issue_date"),
            "ocr_text": ocr_text,
            "extraction_confidence": confidence,
            "extraction_mode": mode,
            "required_fields_json": json.dumps(required_fields, ensure_ascii=False),
            "missing_required_json": json.dumps(missing_required, ensure_ascii=False),
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        doc_id = self.storage.insert_document(payload)
        self.storage.insert_entities(doc_id, normalize_entities(entities), confidence)

        self._link_if_exxelia(doc_id, entities)

        return {
            "document_id": doc_id,
            "mode": mode,
            "confidence": confidence,
            "entities": entities,
            "required_fields": required_fields,
            "missing_required_fields": missing_required,
        }

    def _link_if_exxelia(self, source_doc_id: int, entities: Dict[str, str]) -> None:
        pn = entities.get("product_pn")
        vendor = (entities.get("vendor_name") or "").upper()
        if not pn or vendor != "EXXELIA":
            return

        normalized_pn = pn.strip().upper().replace(" ", "")
        matches = self.storage.find_documents_by_entity("product_pn", normalized_pn, vendor_name="EXXELIA")
        source_type = entities.get("doc_type")

        for m in matches:
            target_id = int(m["id"])
            if target_id == source_doc_id:
                continue
            target_type = m["doc_type"]
            if {source_type, target_type} == {"import_clearance_statement", "coc"}:
                score = 0.95
                link_type = "same_pn"
            else:
                score = 0.7
                link_type = "inferred"

            self.storage.insert_link(
                source_document_id=source_doc_id,
                target_document_id=target_id,
                link_type=link_type,
                score=score,
                evidence={"vendor": "EXXELIA", "product_pn": pn, "source_type": source_type, "target_type": target_type},
            )

    def search_exxelia_by_pn(self, pn: str) -> Dict:
        normalized_pn = pn.strip().upper().replace(" ", "")
        rows = self.storage.find_documents_by_entity("product_pn", normalized_pn, vendor_name="EXXELIA")
        coc = [dict(r) for r in rows if (r["doc_type"] or "").lower() == "coc"]
        imports = [dict(r) for r in rows if (r["doc_type"] or "").lower() == "import_clearance_statement"]
        return {"pn": pn, "coc": coc, "import_clearance_statement": imports, "count": len(rows)}

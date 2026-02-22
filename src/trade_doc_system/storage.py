from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Dict, Iterable, List, Optional


class Storage:
    def __init__(self, db_path: str) -> None:
        self.db_path = db_path
        db_parent = Path(db_path).parent
        if str(db_parent) not in ("", "."):
            db_parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        schema = Path(__file__).with_name("schema.sql").read_text()
        with self._conn() as conn:
            conn.executescript(schema)
            cols = {row[1] for row in conn.execute("PRAGMA table_info(documents)")}
            if "required_fields_json" not in cols:
                conn.execute("ALTER TABLE documents ADD COLUMN required_fields_json TEXT NOT NULL DEFAULT '{}' ")
            if "missing_required_json" not in cols:
                conn.execute("ALTER TABLE documents ADD COLUMN missing_required_json TEXT NOT NULL DEFAULT '[]' ")

    def insert_document(self, payload: Dict) -> int:
        with self._conn() as conn:
            cur = conn.execute(
                """
                INSERT INTO documents (
                    source_file_name, storage_path, sha256, mime_type, vendor_name, doc_type,
                    issue_date, ocr_text, extraction_confidence, extraction_mode,
                    required_fields_json, missing_required_json, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    payload["source_file_name"],
                    payload["storage_path"],
                    payload["sha256"],
                    payload["mime_type"],
                    payload.get("vendor_name"),
                    payload.get("doc_type"),
                    payload.get("issue_date"),
                    payload["ocr_text"],
                    payload["extraction_confidence"],
                    payload["extraction_mode"],
                    payload["required_fields_json"],
                    payload["missing_required_json"],
                    payload["created_at"],
                ),
            )
            return int(cur.lastrowid)

    def insert_entities(self, document_id: int, entities: Iterable[tuple[str, str, str]], confidence: float) -> None:
        with self._conn() as conn:
            conn.executemany(
                """
                INSERT INTO document_entities (document_id, entity_type, entity_value, normalized_value, confidence)
                VALUES (?, ?, ?, ?, ?)
                """,
                [(document_id, k, v, nv, confidence) for k, v, nv in entities],
            )

    def find_documents_by_entity(self, entity_type: str, normalized_value: str, vendor_name: Optional[str] = None) -> List[sqlite3.Row]:
        q = """
        SELECT d.* FROM documents d
        JOIN document_entities e ON d.id = e.document_id
        WHERE e.entity_type = ? AND e.normalized_value = ?
        """
        args = [entity_type, normalized_value]
        if vendor_name:
            q += " AND UPPER(COALESCE(d.vendor_name, '')) = ?"
            args.append(vendor_name.upper())
        with self._conn() as conn:
            return list(conn.execute(q, args))

    def insert_link(self, source_document_id: int, target_document_id: int, link_type: str, score: float, evidence: Dict) -> None:
        with self._conn() as conn:
            conn.execute(
                """
                INSERT INTO document_links (source_document_id, target_document_id, link_type, score, evidence_json)
                VALUES (?, ?, ?, ?, ?)
                """,
                (source_document_id, target_document_id, link_type, score, json.dumps(evidence, ensure_ascii=False)),
            )

    def get_links_for_document(self, document_id: int) -> List[sqlite3.Row]:
        with self._conn() as conn:
            return list(
                conn.execute(
                    "SELECT * FROM document_links WHERE source_document_id = ? OR target_document_id = ?",
                    (document_id, document_id),
                )
            )

    def get_entities_for_document(self, document_id: int) -> List[sqlite3.Row]:
        with self._conn() as conn:
            return list(conn.execute("SELECT * FROM document_entities WHERE document_id = ?", (document_id,)))


    def list_documents(self, limit: int = 50) -> List[sqlite3.Row]:
        with self._conn() as conn:
            return list(conn.execute("SELECT * FROM documents ORDER BY id DESC LIMIT ?", (limit,)))

    def get_document(self, document_id: int) -> Optional[sqlite3.Row]:
        with self._conn() as conn:
            row = conn.execute("SELECT * FROM documents WHERE id = ?", (document_id,)).fetchone()
            return row

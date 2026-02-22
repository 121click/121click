CREATE TABLE IF NOT EXISTS documents (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  source_file_name TEXT NOT NULL,
  storage_path TEXT NOT NULL,
  sha256 TEXT NOT NULL,
  mime_type TEXT NOT NULL,
  vendor_name TEXT,
  doc_type TEXT,
  issue_date TEXT,
  ocr_text TEXT NOT NULL,
  extraction_confidence REAL NOT NULL,
  extraction_mode TEXT NOT NULL,
  required_fields_json TEXT NOT NULL DEFAULT '{}',
  missing_required_json TEXT NOT NULL DEFAULT '[]',
  created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS document_entities (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  document_id INTEGER NOT NULL,
  entity_type TEXT NOT NULL,
  entity_value TEXT NOT NULL,
  normalized_value TEXT NOT NULL,
  confidence REAL NOT NULL,
  FOREIGN KEY(document_id) REFERENCES documents(id)
);

CREATE TABLE IF NOT EXISTS document_links (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  source_document_id INTEGER NOT NULL,
  target_document_id INTEGER NOT NULL,
  link_type TEXT NOT NULL,
  score REAL NOT NULL,
  evidence_json TEXT NOT NULL,
  FOREIGN KEY(source_document_id) REFERENCES documents(id),
  FOREIGN KEY(target_document_id) REFERENCES documents(id)
);

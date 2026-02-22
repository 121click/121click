from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Protocol


REQUIRED_IMPORT_FIELD_PATTERNS: Dict[str, tuple[str, re.Pattern[str]]] = {
    "1": ("declaration_number", re.compile(r"(?:신고번호|1\s*신고번호)\s*[:：]?\s*([A-Z0-9-]{6,})", re.IGNORECASE)),
    "2": ("declaration_date", re.compile(r"(?:신고일|2\s*신고일)\s*[:：]?\s*((?:20\d{2})[-./]\d{1,2}[-./]\d{1,2})")),
    "4": ("bl_awb_number", re.compile(r"(?:B\s*/?\s*L\s*\(\s*AWB\s*\)\s*번호|4\s*B\s*/?\s*L\s*\(\s*AWB\s*\)\s*번호)\s*[:：]?\s*([A-Z0-9-]{6,})", re.IGNORECASE)),
    "6": ("arrival_date", re.compile(r"(?:입항일|6\s*입항일)\s*[:：]?\s*((?:20\d{2})[-./]\d{1,2}[-./]\d{1,2})")),
    "8": ("carry_in_date", re.compile(r"(?:반입일|8\s*반입일)\s*[:：]?\s*((?:20\d{2})[-./]\d{1,2}[-./]\d{1,2})")),
    "33": ("item_name", re.compile(r"(?:품\s*명|33\s*품\s*명)\s*[:：]?\s*([^\n]{2,80})")),
    "35": ("quantity", re.compile(r"(?:수량|35\s*수량)\s*[:：]?\s*([0-9][0-9,./ ]*)", re.IGNORECASE)),
    "36": ("unit_price", re.compile(r"(?:단가|36\s*단가)\s*[:：]?\s*([0-9][0-9,./ ]*)", re.IGNORECASE)),
    "37": ("amount", re.compile(r"(?:금액|37\s*금액)\s*[:：]?\s*([0-9][0-9,./ ]*)", re.IGNORECASE)),
    "38": ("hs_code", re.compile(r"(?:세번부호|38\s*세번부호)\s*[:：]?\s*([0-9]{4}\.?[0-9-]{2,})", re.IGNORECASE)),
    "39": ("taxable_value", re.compile(r"(?:과세가격|39\s*과세가격)\s*[:：]?\s*([0-9][0-9,./ ]*)", re.IGNORECASE)),
}


@dataclass
class ExtractionResult:
    entities: Dict[str, str]
    confidence: float
    mode: str


class LLMExtractor(Protocol):
    def extract(self, text: str) -> Dict[str, str]:
        ...


class RuleBasedCPUExtractor:
    """CPU-only extraction with deterministic regex rules."""

    PN_RE = re.compile(r"(?:P/N|PN|PART\s*NO)\s*[:#-]?\s*([A-Z0-9-]{4,})", re.IGNORECASE)
    INVOICE_RE = re.compile(r"(?:INVOICE\s*NO|INV\s*NO)\s*[:#-]?\s*([A-Z0-9-]{3,})", re.IGNORECASE)
    BL_RE = re.compile(r"(?:B/L|BL\s*NO)\s*[:#-]?\s*([A-Z0-9-]{3,})", re.IGNORECASE)
    DATE_RE = re.compile(r"(20\d{2}[-./]\d{1,2}[-./]\d{1,2})")
    VENDOR_RE = re.compile(r"\b(EXXELIA)\b", re.IGNORECASE)

    def extract(self, text: str) -> ExtractionResult:
        entities: Dict[str, str] = {}
        found = 0

        def pick(regex: re.Pattern[str], key: str):
            nonlocal found
            m = regex.search(text)
            if m:
                found += 1
                entities[key] = m.group(1).strip()

        pick(self.PN_RE, "product_pn")
        pick(self.INVOICE_RE, "invoice_no")
        pick(self.BL_RE, "bl_no")
        pick(self.DATE_RE, "issue_date")
        pick(self.VENDOR_RE, "vendor_name")

        if "coc" in text.lower() or "certificate of conformity" in text.lower():
            entities["doc_type"] = "coc"
            found += 1
        elif "수입수리내역서" in text or ("수입" in text and "수리내역서" in text):
            entities["doc_type"] = "import_clearance_statement"
            found += 1

        confidence = min(1.0, 0.25 + (found * 0.15))
        return ExtractionResult(entities=entities, confidence=confidence, mode="cpu")


class StubLLMExtractor:
    """Simple local LLM fallback stub for development/testing."""

    def extract(self, text: str) -> Dict[str, str]:
        mapping: Dict[str, str] = {}
        lower = text.lower()
        if "part number" in lower and "product_pn" not in mapping:
            part = re.search(r"part number\s*[:#-]?\s*([a-z0-9-]{4,})", lower)
            if part:
                mapping["product_pn"] = part.group(1).upper()
        if "conformity" in lower:
            mapping["doc_type"] = "coc"
        if "import declaration" in lower or "수입수리내역서" in text or "수리내역서" in text:
            mapping["doc_type"] = "import_clearance_statement"
        if "exxelia" in lower:
            mapping["vendor_name"] = "EXXELIA"
        return mapping


def extract_required_import_fields(text: str) -> tuple[Dict[str, str], List[str]]:
    extracted: Dict[str, str] = {}
    missing_codes: List[str] = []
    for code, (field_name, pattern) in REQUIRED_IMPORT_FIELD_PATTERNS.items():
        m = pattern.search(text)
        if not m:
            missing_codes.append(code)
            continue
        value = m.group(1).strip()
        if field_name == "item_name":
            value = value.split("  ")[0].strip()
        extracted[f"import_field_{code}_{field_name}"] = value
    return extracted, missing_codes


def normalize_entities(entities: Dict[str, str]) -> List[tuple[str, str, str]]:
    normalized = []
    for k, v in entities.items():
        nv = v.strip().upper().replace(" ", "")
        normalized.append((k, v, nv))
    return normalized

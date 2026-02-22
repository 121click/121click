from __future__ import annotations

import re
import zlib
from pathlib import Path


def _decode_pdf_literal(value: str) -> str:
    value = value.replace(r"\(", "(").replace(r"\)", ")").replace(r"\\", "\\")
    return value


def _extract_pdf_text_chunks(raw: str) -> list[str]:
    chunks: list[str] = []
    for block in re.findall(r"BT(.*?)ET", raw, flags=re.DOTALL):
        for m in re.findall(r"\((.*?)(?<!\\)\)\s*Tj", block, flags=re.DOTALL):
            chunks.append(_decode_pdf_literal(m))
        for arr in re.findall(r"\[(.*?)\]\s*TJ", block, flags=re.DOTALL):
            for m in re.findall(r"\((.*?)(?<!\\)\)", arr, flags=re.DOTALL):
                chunks.append(_decode_pdf_literal(m))
    return chunks


def extract_text_from_pdf_bytes(content: bytes) -> str:
    raw = content.decode("latin-1", errors="ignore")
    chunks = _extract_pdf_text_chunks(raw)

    if chunks:
        return "\n".join(chunks)

    # fallback: try FlateDecode streams
    text_chunks: list[str] = []
    streams = re.findall(r"stream\r?\n(.*?)\r?\nendstream", raw, flags=re.DOTALL)
    for stream in streams:
        data = stream.encode("latin-1", errors="ignore")
        try:
            inflated = zlib.decompress(data)
        except Exception:
            continue
        text_chunks.extend(_extract_pdf_text_chunks(inflated.decode("latin-1", errors="ignore")))

    return "\n".join(text_chunks)


def extract_text(content: bytes, file_name: str, mime_type: str) -> str:
    lower_name = file_name.lower()
    lower_mime = (mime_type or "").lower()

    if lower_name.endswith(".pdf") or "pdf" in lower_mime:
        return extract_text_from_pdf_bytes(content)

    if lower_name.endswith(".txt") or "text" in lower_mime:
        return content.decode("utf-8", errors="ignore")

    # 이미지 등 바이너리는 현재 OCR 엔진 연동 전 단계이므로 텍스트 없음
    return ""


def guess_mime_type(file_name: str) -> str:
    name = file_name.lower()
    if name.endswith(".pdf"):
        return "application/pdf"
    if name.endswith(".txt"):
        return "text/plain"
    if name.endswith(".png"):
        return "image/png"
    if name.endswith(".jpg") or name.endswith(".jpeg"):
        return "image/jpeg"
    return "application/octet-stream"

"""Bounded provider responses. Never follow redirects with credentials."""

import asyncio
import base64
import io
import json
from urllib.parse import quote

from .transport import check_rate


def segment(key):
    if not key or str(key) in (".", ".."):
        raise ValueError("invalid_response")
    return quote(str(key), safe="")


async def bounded(response, limit=2_000_000):
    body = bytearray()
    async for part in response.content.iter_chunked(65536):
        body.extend(part)
        if len(body) > limit:
            raise ValueError("invalid_response")
    return bytes(body)


async def request(session, url, *, method="GET", binary=False, **options):
    async with (
        asyncio.timeout(25),
        session.request(method, url, allow_redirects=False, **options) as response,
    ):
        check_rate(response)
        if response.status in (401, 403) or 300 <= response.status < 400:
            raise PermissionError("unauthorized")
        if response.status != 200:
            raise ValueError(f"http_{response.status}")
        body = await bounded(response)
        if binary:
            return bytes(body)
        payload = json.loads(body, parse_float=str)
        if not isinstance(payload, (list, dict)):
            raise ValueError("invalid_response")
        return payload


def pdf_document(body):
    if not body.startswith(b"%PDF-") or not body.rstrip().endswith(b"%%EOF"):
        return {}
    from pypdf import PdfReader

    try:
        reader = PdfReader(io.BytesIO(body), strict=True)
        if not 1 <= len(reader.pages) <= 20:
            return {}
        result = {"receiptPdf": base64.b64encode(body).decode()}
    except Exception:
        return {}
    try:
        text = "\n".join(page.extract_text() for page in reader.pages)
        if text.strip():
            result["pdf_text"] = text[:60000]
    except Exception:
        # Valid document with an unsupported text encoding.
        pass
    return result

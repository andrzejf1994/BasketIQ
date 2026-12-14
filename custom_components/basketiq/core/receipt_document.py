"""Extract display text from a supported receipt document without loading its HTML."""

from html.parser import HTMLParser

from ..retailers.lidl_plus.models import _decode_html_blob, _find_html_printed_receipt
from .models import clean


class ReceiptText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
        self.hidden = set()

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "head", "svg", "iframe", "object", "template"):
            self.hidden.add(tag)
        elif not self.hidden and tag in ("br", "p", "div", "tr", "li"):
            self.parts.append("\n")

    def handle_endtag(self, tag):
        self.hidden.discard(tag)
        if not self.hidden and tag in ("td", "th", "span"):
            self.parts.append(" ")

    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)


def extract(raw):
    detail = raw.get("detail", {})
    if not isinstance(detail, dict):
        return None
    document = _find_html_printed_receipt(detail)
    if not document or len(document) > 250_000:
        return None
    document = _decode_html_blob(document)
    if "<" not in document or len(document) > 250_000:
        return None
    parser = ReceiptText()
    parser.feed(document)
    parser.close()
    lines = (" ".join(line.split()) for line in "".join(parser.parts).splitlines())
    safe = (clean(line) for line in lines if line)
    return "\n".join(line for line in safe if isinstance(line, str))[:30_000] or None


def layout(raw):
    """Keep passive HTML structure and discard all source attributes."""
    from html import escape

    class Layout(HTMLParser):
        allowed = frozenset(
            "p div span pre br table thead tbody tfoot tr td th b strong i em hr ul ol li h1 h2 h3".split()
        )
        hidden = frozenset(
            "script style head svg math iframe object template canvas audio video noscript".split()
        )

        def __init__(self):
            super().__init__()
            self.parts = []
            self.blocked = []

        def handle_starttag(self, tag, attrs):
            if tag in self.hidden:
                self.blocked.append(tag)
            elif not self.blocked and tag in self.allowed:
                self.parts.append(f"<{tag}>")

        def handle_endtag(self, tag):
            if self.blocked:
                if tag == self.blocked[-1]:
                    self.blocked.pop()
            elif tag in self.allowed and tag not in ("br", "hr"):
                self.parts.append(f"</{tag}>")

        def handle_data(self, data):
            if not self.blocked:
                safe = clean(data)
                self.parts.append(escape(safe if isinstance(safe, str) else data))

    detail = raw.get("detail")
    document = _find_html_printed_receipt(detail) if isinstance(detail, dict) else None
    if not document or len(document) > 250_000:
        return None
    parser = Layout()
    parser.feed(_decode_html_blob(document))
    parser.close()
    return (
        '<!doctype html><meta charset="utf-8"><meta http-equiv="Content-Security-Policy" '
        "content=\"default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'\">"
        + "<style>html,body{background:#fff;color:#161616;color-scheme:light}body{font:14px monospace;overflow-wrap:anywhere}span{display:block}</style>"
        + "".join(parser.parts)
    )


def pdf(raw):
    """Recognize explicitly embedded PDF bytes, without fetching source URLs."""
    import base64
    import binascii

    if not isinstance(raw, dict):
        return None
    for source in (raw, raw.get("detail")):
        if not isinstance(source, dict):
            continue
        document = source.get("receiptPdf")
        attachment = source.get("document")
        if (
            document is None
            and isinstance(attachment, dict)
            and attachment.get("mimeType") == "application/pdf"
        ):
            document = attachment.get("data")
        if not isinstance(document, str):
            continue
        document = document.removeprefix("data:application/pdf;base64,")
        if len(document) > 2_800_000:
            continue
        try:
            content = base64.b64decode(document, validate=True)
        except ValueError, binascii.Error:
            continue
        if content.startswith(b"%PDF-") and content.rstrip().endswith(b"%%EOF"):
            return document
    return None

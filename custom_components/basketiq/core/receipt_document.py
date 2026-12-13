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

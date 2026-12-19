"""Text of a saved HTML page: unescapes the page's script data and strips the tags."""
import html, re


def html_text(raw):
    raw = re.sub(r'\\u([0-9a-fA-F]{4})', lambda m: chr(int(m.group(1), 16)), raw).replace('\\"', '"').replace('\\n', '\n')
    raw = re.sub(r'<(script|style)\b[^>]*>', '\n', raw)
    raw = re.sub(r'<[^>]+>', '\n', raw)
    return html.unescape(html.unescape(raw))

"""textlib.py: the shared text routines of this entry's tools and check_card.py (no network, no state).
flat_xml(path, part): the text of an official California bill XML, tags replaced by spaces, entities resolved, whitespace
collapsed; part = 'whole' (every word of the print file), 'digest' (caml:DigestText), 'bill' (caml:Bill: the text the bill
would enact). flat_html(path): the visible text of a saved HTML page (script and style blocks left out).
flat_pdf(path): the PDF's text layer (pdftotext, reading order). straight(s): curly marks and dashes made plain.
alnum(s): letters and digits only, lower case."""
import html, re, subprocess


def straight(s):
    return (s.replace('\u2019', "'").replace('\u2018', "'").replace('\u201c', '"').replace('\u201d', '"')
            .replace('\u2013', '-').replace('\u2014', '-').replace('\u00a0', ' '))


def ws(s):
    return re.sub(r'\s+', ' ', s).strip()


def flat_xml(path, part='whole'):
    s = open(path, encoding='utf-8').read()
    if part == 'digest':
        m = re.search(r'<caml:DigestText>(.*?)</caml:DigestText>', s, re.S)
        s = m.group(1)
    elif part == 'bill':
        m = re.search(r'<caml:Bill[ >](.*?)</caml:Bill>', s, re.S)
        s = m.group(1)
    s = re.sub(r'<!--.*?-->', ' ', s, flags=re.S)
    return ws(html.unescape(re.sub(r'<[^>]+>', ' ', s)))


def flat_html(path):
    s = open(path, encoding='utf-8').read()
    s = re.sub(r'(?is)<(script|style|noscript)[^>]*>.*?</\1>', ' ', s)
    return ws(html.unescape(re.sub(r'<[^>]+>', ' ', s)))


def flat_html_all(path):
    s = open(path, encoding='utf-8').read()
    return ws(html.unescape(re.sub(r'<[^>]+>', ' ', s)))


def flat_pdf(path):
    return ws(subprocess.run(['pdftotext', path, '-'], capture_output=True, text=True, check=True).stdout)


def alnum(s):
    return re.sub(r'[^a-z0-9]', '', straight(s).lower())


def found(sentence, text):
    """A sentence is found when its letters and digits stand, in order and unbroken, in the text's letters and digits."""
    return alnum(sentence) in alnum(text)


TERM_RE = re.compile(r'embedded\s+evaluators?\b', re.I)


def count_a(text, term_re=TERM_RE):
    """count A: a regular expression over the text with whitespace collapsed (singular and plural together)."""
    return len(term_re.findall(text))


def count_b(text, letters='embeddedevaluator'):
    """count B: occurrences of the letters alone in the text reduced to letters (a plural holds the singular's letters)."""
    t = re.sub(r'[^a-z]', '', straight(text).lower())
    return t.count(letters)


def flat_docx(path):
    """The text of a .docx file (the Legislature's bill analyses): the w:t runs in document order, a space at each paragraph,
    line break or tab, entities resolved, whitespace collapsed."""
    import zipfile
    x = zipfile.ZipFile(path).read('word/document.xml').decode('utf-8', 'replace')
    out = []
    for m in re.finditer(r'<w:t(?:\s[^>]*)?>([^<]*)</w:t>|</w:p>|<w:br[^>]*/>|<w:tab\s*/>', x):
        out.append(m.group(1) if m.group(1) is not None else ' ')
    return ws(html.unescape(''.join(out)))

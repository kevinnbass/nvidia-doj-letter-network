"""Find a sentence in a .docx (word/document.xml text, whitespace collapsed). usage: python3 -B -I build/docx_find.py <docx> <sentence>; exit 0 found, 1 not"""
import zipfile, re, sys, html
x = zipfile.ZipFile(sys.argv[1]).read('word/document.xml').decode('utf-8')
t = ' '.join(html.unescape(re.sub(r'<[^>]+>', ' ', re.sub(r'</w:p>', '\n', x))).split())
t = re.sub(r'\s+([,.;:])', r'\1', t)
s = ' '.join(sys.argv[2].split()); ok = s in t
i = t.find(s); print('FOUND' if ok else 'NOT FOUND', repr(t[max(0, i - 120):i + len(s) + 60]) if ok else '')
sys.exit(0 if ok else 1)

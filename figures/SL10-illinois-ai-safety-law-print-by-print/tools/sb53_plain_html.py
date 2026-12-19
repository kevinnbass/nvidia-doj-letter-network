#!/usr/bin/env python3
"""sb53_plain_html.py: writes pages/california/CA-SB53-2025-CHP.plain.html from the Legislature's official XML
(pages/california/CA-SB53-2025-CHP.xml), the act only (element caml:Bill; the Legislative Counsel's Digest is left out,
as in OVERLAP_RULE.md). Each caml:Num (SECTION 1., SEC. 2., 22757.12. ...) becomes a bold line, each <p> a paragraph;
the words are the XML's own (tags removed, entities decoded, spaces joined). No styling from any website.
  python3 -I -B tools/sb53_plain_html.py"""
import html, os, re
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
s = open(os.path.join(H, 'pages', 'california', 'CA-SB53-2025-CHP.xml'), encoding='utf-8').read()
s = s[s.find('<caml:Bill '):]
out = ['<!doctype html><html><head><meta charset="utf-8"><title>California SB 53 (Chapter 138, Statutes of 2025), plain rendering of the official XML</title>',
       '<style>@page{size:4.6in 11in;margin:0.5in 0.4in}body{font-family:"Liberation Serif","Times New Roman",serif;font-size:12pt;'
       'line-height:1.45;color:#000;max-width:3.8in}p{margin:0 0 0.5em 0}.n{font-weight:bold;margin:0.8em 0 0.2em 0}'
       '.t{font-size:10pt;margin-bottom:1.2em}</style></head><body>',
       '<p class="t">California Senate Bill 53, Chapter 138, Statutes of 2025. Text of the Legislature\'s official XML (element caml:Bill), '
       'set plainly; no page or line numbers exist in the XML.</p>']
for m in re.finditer(r'<caml:Num>(.*?)</caml:Num>|<p>(.*?)</p>', s, re.S):
    if m.group(1):
        out.append('<p class="n">' + html.escape(m.group(1).strip()) + '</p>')
        continue
    t = re.sub(r'<span class="EnSpace"/>', ' ', m.group(2))
    t = html.unescape(re.sub(r'<[^>]+>', '', t))
    t = re.sub(r'\s+', ' ', t).strip()
    out.append('<p>' + html.escape(t) + '</p>')
out.append('</body></html>\n')
open(os.path.join(H, 'pages', 'california', 'CA-SB53-2025-CHP.plain.html'), 'w', encoding='utf-8').write('\n'.join(out))

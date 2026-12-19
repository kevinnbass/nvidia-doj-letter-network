#!/usr/bin/env python3
"""plain_print.py: writes a print of SB 53 as plain HTML from the Legislature's official XML, for the crops.
  python3 -I -B build/plain_print.py <PRINT xml> <out.html> "<title line>"
The act only (element caml:Bill; the Legislative Counsel's Digest is left out). The XML processing instructions of an
amended print are removed first (they hold the matter struck out and the editor's insertion marks; they are not the text of
the print), as build/h1_count.py reads the prints. Each caml:Num becomes a bold line, each <p> a paragraph; the words are
the XML's own (tags removed, entities decoded, spaces joined). Set as the posted entry SL4 set the chaptered print
(tools/sb53_plain_html.py there): serif 12 pt on a page 4.6 inches wide, one sentence
starting each line (round 2). No styling from any website."""
import html, re, sys
src, out, title = sys.argv[1], sys.argv[2], sys.argv[3]
s = open(src, encoding='utf-8').read()
s = s[s.find('<caml:Bill '):]
s = re.sub(r'<\?xm-.*?\?>', '', s, flags=re.S)
assert '<?' not in s
o = ['<!doctype html><html><head><meta charset="utf-8"><title>' + html.escape(title) + '</title>',
     '<style>@page{size:4.6in 11in;margin:0.5in 0.4in}body{font-family:"Liberation Serif","Times New Roman",serif;font-size:12pt;'
     'line-height:1.45;color:#000;max-width:3.8in}p{margin:0 0 0.5em 0}.n{font-weight:bold;margin:0.8em 0 0.2em 0}'
     '.t{font-size:10pt;margin-bottom:1.2em}</style></head><body>',
     '<p class="t">' + html.escape(title) + '. Text of the Legislature\'s official XML (element caml:Bill), set plainly; '
     'no page or line numbers exist in the XML.</p>']
for m in re.finditer(r'<caml:Num>(.*?)</caml:Num>|<p>(.*?)</p>', s, re.S):
    if m.group(1):
        o.append('<p class="n">' + html.escape(m.group(1).strip()) + '</p>')
        continue
    t = re.sub(r'<span class="EnSpace"/>', ' ', m.group(2))
    t = html.unescape(re.sub(r'<[^>]+>', '', t))
    t = re.sub(r'\s+', ' ', t).strip()
    if t:
        # round 2: each sentence starts a line of its own (the XML holds no line breaks; so a crop of whole lines ends where its
        # sentence ends). A sentence ends at a period after a small letter, a digit or a closing parenthesis, before a capital.
        o.append('<p>' + '<br>'.join(html.escape(x) for x in re.split(r'(?<=[a-z0-9)]\.)\s+(?=[A-Z])', t)) + '</p>')
o.append('</body></html>\n')
open(out, 'w', encoding='utf-8').write('\n'.join(o))

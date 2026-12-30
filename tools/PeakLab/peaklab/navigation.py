"""Internal destinations shared by the Word and offline HTML writers."""
from html import escape
import re
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import RGBColor

TAG = re.compile(r"\[(@|fig:|tab:|sec:)([^\]\n]*)\]")
NAMES = {"@":"Ref", "fig:":"Fig", "tab:":"Table", "sec:":"Chapter"}


def destination(prefix, number):
    return NAMES[prefix] + str(number)


def label(prefix, number):
    return {"@":f"[{number}]", "fig:":f"图 {number}", "tab:":f"表 {number}", "sec:":f"第 {number} 章"}[prefix]


def mark(paragraph, target, number):
    start=OxmlElement("w:bookmarkStart")
    start.set(qn("w:id"),str(number))
    start.set(qn("w:name"),target)
    end=OxmlElement("w:bookmarkEnd")
    end.set(qn("w:id"),str(number))
    # Keep any paragraph properties first.
    pos=int(paragraph._p.pPr is not None)
    paragraph._p.insert(pos,start)
    paragraph._p.append(end)


def link(paragraph, target, text):
    anchor=OxmlElement("w:hyperlink")
    anchor.set(qn("w:anchor"),target)
    run=paragraph.add_run(text)
    run.font.color.rgb=RGBColor.from_string("1A5299")
    anchor.append(run._r)
    paragraph._p.append(anchor)
    return f'<a href="#{target}">{escape(text)}</a>'


def rich(paragraph, text, numbers):
    parts=[]
    cursor=0
    for match in TAG.finditer(text):
        before=text[cursor:match.start()]
        paragraph.add_run(before)
        parts.append(escape(before))
        prefix,key=match.groups()
        number=numbers[prefix][key]
        parts.append(link(paragraph,destination(prefix,number),label(prefix,number)))
        cursor=match.end()
    paragraph.add_run(text[cursor:])
    return "".join(parts)+escape(text[cursor:])

"""Follow the real Word PDF tag tree and resolve marked content against page text.
Run separately with pypdf and pdfplumber. This is a fixture test, not a conformance checker.
"""
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
import json,sys
from pypdf import PdfReader
import pdfplumber

def compact(s):
    return ''.join(s.split())


def audit(root):
    info=json.loads((root/'word-check.json').read_text('utf8'))
    sample=json.loads((root/'results.json').read_text('utf8'))['word']
    for file,field in [('thesis.pdf','pdf_sha256'),('thesis.docx','source_sha256')]:
        assert sha256((root/file).read_bytes()).hexdigest()==info[field].lower()
    reader=PdfReader(root/'thesis.pdf')
    assert reader.root_object['/MarkInfo']['/Marked']
    pages={p.indirect_reference.idnum:i for i,p in enumerate(reader.pages,1)}
    assert len(pages)==info['pages']
    chars=defaultdict(list)
    with pdfplumber.open(root/'thesis.pdf') as pdf:
        for i,pg in enumerate(pdf.pages,1):
            for c in pg.chars:
                if c.get('mcid') is not None:
                    chars[i,c['mcid']].append(c['text'])
    order=[]
    links=[]
    used=[]
    def walk(obj,page=None):
        v=obj.get_object() if hasattr(obj,'get_object') else obj
        if isinstance(v,list):
            return ''.join(walk(x,page) for x in v)
        if isinstance(v,dict):
            if '/Pg' in v:page=pages[v['/Pg'].indirect_reference.idnum]
            if v.get('/Type')=='/OBJR':
                link=v['/Obj']
                if link.get('/Subtype')=='/Link':
                    dst=link.get('/Dest') or link['/A']['/D']
                    links.append(pages[dst[0].idnum])
                return ''
            if '/MCID' in v:
                return walk(v['/MCID'],page)
            item={'role':str(v.get('/S','')),'page':page}
            order.append(item)
            text=walk(v.get('/K',[]),page)
            if item['role']=='/Figure':
                item['alt']=v.get('/Alt')
            item['text']=compact(text)
            return text
        if isinstance(v,int):
            used.append((page,int(v)))
            return ''.join(chars[page,int(v)])
        return ''
    walk(reader.root_object['/StructTreeRoot']['/K'])
    roles=[a['role'] for a in order]
    assert roles.count('/Figure')==roles.count('/Caption')==roles.count('/Table')==1
    assert roles.count('/TH')>=2 and roles.count('/TD')>=20
    assert [a['text'] for a in order if a['role']=='/Link']==['图1','表1']
    assert [p.get('/Tabs') for p in reader.pages]==['/S']*len(pages)
    fig=order[roles.index('/Figure')]
    assert compact(fig['alt'])==compact(sample['alt'])==compact(info['alt'])
    assert links==[fig['page'],order[roles.index('/H2')]['page']]
    expected=[('/Title','合成XRD双峰'),('/H1','摘要'),('/H1','第1章'),('/Link','图1'),('/Link','表1'),
              ('/H1','图件'),('/Figure',''),('/Caption','图1'+compact(sample['caption'])),
              ('/P','关联数据s1'),('/H1','数据表与分析依据'),('/H2','表1'),
              ('/Table',''),('/TH','参数/区间'),('/TH','数值或说明'),('/TD','35.1'),('/TD','35.44'),
              ('/TD','0.089469'),('/TD','旧拟合器')]
    pos=-1
    sequence=[]
    for role,prefix in expected:
        found=next((n for n,item in enumerate(order) if n>pos and item['role']==role and item['text'].startswith(prefix)),None)
        if found is None:
            raise AssertionError((role,prefix,[(x['role'],x['text'][:36]) for x in order if x['role']==role][:35]))
        pos=found
        sequence.append(dict(index=pos,tag=role,page=order[pos]['page'],starts_with=prefix))
    assert all(page is not None for page,_ in used)
    missing=[k for k,v in chars.items() if compact(''.join(v)) and k not in set(used)]
    assert not missing,missing[:6]
    result=dict(pages=len(pages),tags=len(roles),sequence=sequence,links_destination_pages=links,
                word_and_pdf_alt=fig['alt'],marked_text_groups=len(chars),unreferenced_text_groups=missing,
                limit='Synthetic sample only. Selected tag order, alt and internal destinations. No screen reader or formal PDF/UA certification.')
    with (root/'reading-order.json').open('x',encoding='utf8') as fh:
        json.dump(result,fh,ensure_ascii=False,indent=2)
    print('tagged PDF',len(pages),'pages',len(sequence),'checkpoints',len(chars),'text groups, links',links)


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Do not disable assertions')
    audit(Path(sys.argv[1]))

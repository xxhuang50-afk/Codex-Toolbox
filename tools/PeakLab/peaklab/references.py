"""Local CSL-JSON adapter to the existing editable one-key-per-line bibliography."""
import hashlib
import json
import re
import unicodedata

KEY = re.compile(r"[A-Za-z][\w-]{0,39}", re.ASCII)
DOI = re.compile(r"\b10\.\d{4,9}/[^\s<>\"，。；]+",re.I)


def compact(value):
    if isinstance(value, bool) or not isinstance(value, (str, int)):
        return ""
    return " ".join("".join(c for c in str(value) if c in "\n\t\r" or
                         (ord(c)>=32 and ord(c) not in (65534,65535) and not 0xd800<=ord(c)<=0xdfff)).split())


def doi_key(line):
    m=DOI.search(line)
    return m.group().rstrip(".,;").casefold() if m else ""


def parse_lines(text):
    errors, warnings, refs, dois = [], [], {}, {}
    for i, line in enumerate(text.splitlines(),1):
        if not line.strip():
            continue
        key,_,value=line.strip().partition(" ")
        value=value.strip()
        if not KEY.fullmatch(key) or not value:
            errors.append(f"文献第 {i} 行需要英文键、空格及完整条目")
        elif key in refs:
            errors.append("重复文献 "+key)
        else:
            refs[key]=value
            if "待补齐" in value:
                warnings.append("待补全书目 "+key)
            doi=doi_key(value)
            if doi:
                if doi in dois:
                    warnings.append(f"重复 DOI，请核对 {dois[doi]} 和 {key}")
                else:
                    dois[doi]=key
    return refs,dois,errors,warnings


def author_name(a):
    if not isinstance(a, dict):
        return ""
    return compact(a.get("literal")) or " ".join(filter(None,
        (compact(a.get(k)) for k in ("given","non-dropping-particle","family","suffix"))))


def year_of(item):
    d=item.get("issued")
    if not isinstance(d,dict):
        return ""
    parts=d.get("date-parts")
    if isinstance(parts,list) and parts and isinstance(parts[0],list) and parts[0]:
        return compact(parts[0][0])
    return compact(d.get("literal"))


def preview(text, bibliography):
    try:
        items=json.loads(text.lstrip("\ufeff"))
    except (json.JSONDecodeError, RecursionError) as exc:
        raise ValueError("请导入 UTF-8 CSL-JSON 文件") from exc
    if not isinstance(items,list) or not 1<=len(items)<=500:
        raise ValueError("CSL-JSON 应为 1 至 500 条文献组成的数组")
    refs,dois,errors,warnings=parse_lines(bibliography)
    if errors:
        raise ValueError("请先修正原书目。"+errors[0])
    def normalize(v):
        return unicodedata.normalize("NFKC",compact(v)).casefold()
    seen={normalize(line):k for k,line in refs.items()}
    added=[]
    skipped=[]
    for i,item in enumerate(items,1):
        if not isinstance(item,dict) or not compact(item.get("title")):
            skipped.append(f"第 {i} 条没有可用篇名")
            continue
        authors=item.get("author",[])
        if not isinstance(authors,list):
            authors=[]
        names=", ".join(filter(None,map(author_name,authors)))
        year=year_of(item)
        journal=compact(item.get("container-title")) or compact(item.get("publisher"))
        details=", ".join(filter(None,[journal,*[compact(item.get(k)) for k in ("volume","issue","page")]]))
        doi=doi_key(compact(item.get("DOI")))
        if item.get("DOI") and not doi:
            warnings.append(f"第 {i} 条 DOI 格式未识别，请核对原件")
        title=compact(item["title"])
        ref=". ".join(filter(None,(names,title,details,year,"https://doi.org/"+doi if doi else "")))
        missing="、".join(label for label,value in (("作者",names),("年份",year),("出处",journal)) if not value)
        if missing:
            ref+=f" （待补齐{missing}）"
        same=dois.get(doi) if doi else seen.get(normalize(ref))
        if same:
            skipped.append(f"第 {i} 条与 {same} 的 DOI 或条目相同，请核对")
            continue
        preferred=compact(item.get("citation-key")) or compact(item.get("id"))
        seed=doi or normalize(ref)
        key=preferred if KEY.fullmatch(preferred) else "ref"+hashlib.sha256(seed.encode()).hexdigest()[:12]
        if key in refs:
            n=2
            while key[:34]+"_"+str(n) in refs:
                n+=1
            key=key[:34]+"_"+str(n)
            warnings.append(f"第 {i} 条键冲突，建议使用 {key}")
        if missing:
            warnings.append(f"{key} 请补齐{missing}")
        refs[key]=ref
        if doi:
            dois[doi]=key
        seen[normalize(ref)]=key
        added.append(key+" "+ref)
    if len(bibliography)+sum(len(line)+1 for line in added)>320000:
        raise ValueError("超出书目容量，请分批核对")
    return dict(added=added,skipped=skipped,warnings=warnings)

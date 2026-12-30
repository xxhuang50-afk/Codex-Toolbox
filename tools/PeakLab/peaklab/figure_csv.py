"""Read-only compatibility with legacy Figure_Provenance.csv. Never import rows as commands."""
import csv, hashlib, os, re, stat
from pathlib import Path
HEADER=('figure','panel','source_path_from_Idaho','source_object_or_acquisition','source_file_SHA256','processing','calibration_or_check')
def plain(p,folder=False):
    st=p.lstat()
    if getattr(st,'st_file_attributes',0)&0x1400 or not (stat.S_ISDIR(st.st_mode) if folder else stat.S_ISREG(st.st_mode) and st.st_nlink==1):
        raise ValueError('拒绝链接、占位符或非普通文件')
    return st
def verify_figures(manifest,root):
    root=Path(root).absolute()
    plain(root,True)
    root=root.resolve(strict=True)
    if root==root.parent or root==Path.home().resolve():raise ValueError('请选择明确的项目子目录')
    manifest=Path(manifest)
    if plain(manifest).st_size>16_000_000:raise ValueError('来源表过大')
    result=[]
    with manifest.open('r',encoding='utf-8-sig',newline='') as f:
        rows=csv.reader(f,strict=True)
        if tuple(next(rows,[]))!=HEADER:raise ValueError('不能识别的图件来源表头')
        seen=set()
        for index,row in enumerate(rows,2):
            if len(row)!=7:raise ValueError('列数不符，记录 '+str(index))
            fig,panel,path,loc,digest,proc,cal=row
            if not fig.strip() or not re.fullmatch('[0-9a-fA-F]{64}',digest):raise ValueError('图号或摘要无效，记录 '+str(index))
            parts=path.replace('\\','/').split('/')
            if any(n in ('','.','..') or n.endswith((' ','.')) or re.search(r'[<>:"|?*\x00-\x1f]',n)
                   or n.casefold() in ('.git','.ssh','.aws','.codex','.env') for n in parts):
                raise ValueError('只接受项目内相对路径，记录 '+str(index))
            p=root
            key=(fig,panel,path,loc)
            if key in seen:raise ValueError('重复来源对象，记录 '+str(index))
            seen.add(key)
            try:
                for part in parts[:-1]:
                    p=p/part
                    plain(p,True)
                p=p/parts[-1]
                st=plain(p)
                if root not in p.resolve(strict=True).parents:raise ValueError('越界')
                with p.open('rb') as stream:
                    if not os.path.samestat(st,os.fstat(stream.fileno())):raise ValueError('打开时文件已改变')
                    match=hashlib.file_digest(stream,'sha256').hexdigest()==digest.lower()
                now=plain(p)
                if not os.path.samestat(st,now) or (st.st_size,st.st_mtime_ns)!=(now.st_size,now.st_mtime_ns):raise ValueError('核对时文件已改变')
                state='一致' if match else '内容改变'
            except FileNotFoundError:state='源文件缺失'
            except PermissionError:state='不可读'
            result.append({'record':index,'figure':fig,'panel':panel,'state':state,'processing_recorded':bool(proc.strip()),'check_recorded':bool(cal.strip())})
    if not result:raise ValueError('来源表为空')
    return result

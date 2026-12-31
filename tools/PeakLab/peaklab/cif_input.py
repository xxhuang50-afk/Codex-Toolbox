"""Strict adapter for ordered, single-block, fractional small-structure CIFs."""
import base64
import binascii
import json
import math
from pathlib import PurePosixPath

import gemmi
import numpy as np

from .materials import Interface, Surface, basis
from .provenance import digest


def _number(value):
    return gemmi.cif.as_number(gemmi.cif.as_string(value)) if value else float("nan")


def _group(block, small):
    if small.check_spacegroup():
        raise ValueError("CIF 空间群标识矛盾或不可识别，请核对符号、设置和操作")
    group = small.spacegroup
    if group is None and small.spacegroup_number:
        options = [s for s in gemmi.spacegroup_table() if s.number == small.spacegroup_number]
        if len(options) == 1:
            group = options[0]
    if group is None:
        raise ValueError("缺少无歧义的空间群。请提供含设置的 H-M 符号或完整对称操作。")
    if small.symops:
        ops = {gemmi.Op(x).wrap().triplet() for x in small.symops}
        if ops != {op.wrap().triplet() for op in group.operations()}:
            raise ValueError("CIF 对称操作不完整或与空间群不一致")
    for key in ("_space_group_IT_number", "_symmetry_Int_Tables_number"):
        if block.find_value(key) and _number(block.find_value(key)) != group.number:
            raise ValueError("空间群编号与指定设置不一致")
    if not small.cell.is_compatible_with_spacegroup(group):
        raise ValueError("晶胞度量与声明的空间群不符")
    return group


def read_cif(name, raw):
    if not raw or len(raw) > 2*1024**2:
        raise ValueError("每份 CIF 须为非空、至多 2 MiB 的文件")
    if not isinstance(name,str) or not name.strip() or len(name)>256:
        raise ValueError("CIF 文件名无效")
    try:
        document=gemmi.cif.read_string(raw.decode('utf-8-sig'))
        if len(document)!=1:
            raise ValueError("请先拆分多个 data_ 数据块")
        block=document.sole_block()
        cell=[_number(block.find_value('_cell_'+t)) for t in
              ('length_a','length_b','length_c','angle_alpha','angle_beta','angle_gamma')]
        matrix=basis(cell)
        cols=[block.find_values('_atom_site_fract_'+c) for c in 'xyz']
        n=len(cols[0])
        if not 1<=n<=4096 or any(len(c)!=n for c in cols):
            raise ValueError("需要完整的原子分数坐标列和 1 至 4096 个位点")
        if any(not math.isfinite(_number(v)) or abs(_number(v))>1000 for c in cols for v in c):
            raise ValueError("分数坐标缺失或超出范围")
        occ=block.find_values('_atom_site_occupancy')
        if len(occ) and (len(occ)!=n or any(_number(v)!=1. for v in occ)):
            raise ValueError("当前只接受全占位有序晶体，拒绝空缺、分占位和未知占位")
        if any(len(block.find_values(k))>192 for k in
               ('_space_group_symop_operation_xyz','_symmetry_equiv_pos_as_xyz')):
            raise ValueError("对称操作数超出上限")
        small=gemmi.make_small_structure_from_block(block)
        group=_group(block,small)
        if len(small.sites)!=n:
            raise ValueError("请提供原子标签及有效元素符号")
        operations=list(group.operations())
        if len(operations)*n>50000:
            raise ValueError("结构展开过大，请先简化输入")
        # Only collapse symmetry equivalents of the same input site, never two independent sites.
        positions, species=[], []
        for i,site in enumerate(small.sites):
            element=site.element.atomic_number
            if not element or site.occ!=1 or not site.label:
                raise ValueError(f"位点 {i+1} 缺有效元素、标签或完整占位")
            point=[_number(c[i]) for c in cols]
            if not np.allclose(point,list(site.fract),rtol=0,atol=1e-9):
                raise ValueError("位点顺序或分数坐标无法确认")
            orbit=[]
            for op in operations:
                v=np.mod(op.apply_to_xyz(point),1)
                if orbit:
                    diff=v-np.asarray(orbit)
                    if np.any(np.linalg.norm((diff-np.rint(diff))@matrix,axis=1)<1e-6):
                        continue
                orbit.append(v)
            positions.extend(p.tolist() for p in orbit)
            species.extend([element]*len(orbit))
            if len(positions)>4096:
                raise ValueError("展开后超过 4096 个原子")
        structure=Surface(cell=cell,positions=positions,species=species)
        source=dict(name=PurePosixPath(name.replace("\\","/")).name,sha256=digest(raw),
                    parser="Gemmi "+gemmi.__version__,block=block.name,
                    declared=group.xhm(),number=group.number,sites=n,atoms=len(positions),
                    occupancy="full" if len(occ) else "assumed full (column absent)")
        return structure,source
    except (RuntimeError,IndexError,OverflowError,TypeError,UnicodeError) as e:
        raise ValueError("CIF 语法、晶胞或对称操作无法解析") from e


def decode_interface(raw, xrd_source=None):
    """A DEV09 surface is still valid. A CIF surface permits only index overrides."""
    data=json.loads(raw)
    if not isinstance(data,dict):
        raise ValueError("需要包含 film 和 substrate 的结构对象")
    sources={}
    for key in ("film","substrate"):
        side=data.get(key)
        if isinstance(side,dict) and "xrd" in side:
            parent=side.pop("xrd")
            if xrd_source is None or set(side)-{"plane","u","v","repeat"}:
                raise ValueError("XRD 立方晶胞不能再指定其他结构源")
            a,meta=xrd_source(parent)
            data[key]=dict(cell=[a,a,a,90,90,90],**side)
            sources[key]=meta
            continue
        if not isinstance(side,dict) or "cif" not in side:
            continue
        file=side.pop("cif")
        if set(side)-{"plane","u","v","repeat"} or not isinstance(file,dict) or set(file)!={"name","raw","sha256"}:
            raise ValueError("CIF 模式只允许设置晶面、两个面内方向和周期，不可混入其他晶胞")
        try:
            content=base64.b64decode(file["raw"],validate=True)
        except (binascii.Error,ValueError,TypeError) as e:
            raise ValueError("CIF 原始数据无效") from e
        if digest(content)!=file['sha256']:
            raise ValueError("CIF 原始文件 SHA-256 不匹配")
        surface,sources[key]=read_cif(file["name"],content)
        data[key]={**surface.model_dump(),**side}
    return Interface.model_validate(data),sources

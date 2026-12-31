"""Knowledge exchange v1. Plain data only, no path access or remote calls."""
from __future__ import annotations
import json
from typing import Annotated, Literal
from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, model_validator
from .provenance import digest

API_VERSION = "knowledge/1"
Hash = Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]


def text_id(pages):
    # Keep the original JSON whitespace for files created before DEV14.
    return digest(json.dumps(pages, ensure_ascii=False).encode())


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)


class Cue(Record):
    start: float = Field(ge=0, le=1e9)
    end: float = Field(ge=0, le=1e9)
    text: str = Field(min_length=1)


Cues = TypeAdapter(Annotated[list[Cue], Field(min_length=1, max_length=25000)])


def transcript(raw):
    try:
        cues = Cues.validate_json(raw)
    except ValueError as exc:
        raise ValueError("请选择 VideoNotes 导出的 transcript.json 时间片数组") from exc
    if any(c.end < c.start or not c.text.strip() for c in cues):
        raise ValueError("字幕时间顺序或文字无效")
    return cues


class DocumentText(Record):
    filename: str = Field(min_length=1, max_length=256)
    sha256: Hash
    pages: list[str] = Field(min_length=1, max_length=500)
    text_sha256: Hash

    @model_validator(mode="after")
    def verify(self):
        if any(c in self.filename for c in "/\\") or any(ord(c)<32 for c in self.filename):
            raise ValueError("仅接受文件名")
        if sum(map(len,self.pages)) > 800000 or not any(x.strip() for x in self.pages):
            raise ValueError("正文为空或超过 80 万字符")
        if self.text_sha256 != text_id(self.pages):
            raise ValueError("文献正文与索引摘要不符，请重新导入")
        if self.filename.lower().endswith('.json'):
            if len(self.pages) != 1:
                raise ValueError("字幕记录只能包含一个数组")
            transcript(self.pages[0])
        return self


Documents = Annotated[list[DocumentText],Field(max_length=40)]


def check_size(docs):
    if len(docs)>40 or sum(len(p) for d in docs for p in d.pages)>1500000:
        raise ValueError("每项目最多 40 份、150 万字符")
    return docs


def checksum(docs):
    content=[d.model_dump() for d in docs]
    return digest(json.dumps([API_VERSION,content],ensure_ascii=False,sort_keys=True).encode())


class Archive(Record):
    schema_id: Literal["knowledge/1"]
    documents: Documents
    checksum: Hash

    @model_validator(mode="after")
    def verify(self):
        check_size(self.documents)
        if self.checksum != checksum(self.documents):
            raise ValueError("资料包摘要不符，请从原项目重新导出")
        return self


def export(docs):
    return Archive(schema_id=API_VERSION,documents=docs,checksum=checksum(docs))


def merge(current,archive):
    """Return a proposal only. Reject the entire batch on conflict."""
    seen={d.sha256:d.text_sha256 for d in current}
    added=[]
    skipped=[]
    for d in archive.documents:
        if d.sha256 in seen:
            if seen[d.sha256]!=d.text_sha256:
                raise ValueError("相同来源的提取正文不一致，请核对原文件或提取版本")
            skipped.append(d.filename)
        else:
            added.append(d)
            seen[d.sha256]=d.text_sha256
    check_size(current+added)
    return dict(added=added,skipped=skipped)

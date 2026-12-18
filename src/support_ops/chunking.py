import re
from pathlib import Path

from pydantic import BaseModel

HEADING = re.compile(r"^(#{1,6})\s+(.*)$")


class Chunk(BaseModel):
    source: str    # file name, e.g. "refund-policy.md"
    section: str   # nearest markdown heading
    index: int     # position of this chunk within its section
    text: str


def split_sections(text: str) -> list[tuple[str, str]]:
    """Split markdown into (heading, body) pairs. Text before any heading goes under 'Introduction'."""
    sections: list[tuple[str, str]] = []
    title, buffer = "Introduction", []
    for line in text.splitlines():
        match = HEADING.match(line)
        if match:
            body = "\n".join(buffer).strip()
            if body:
                sections.append((title, body))
            title, buffer = match.group(2).strip(), []
        else:
            buffer.append(line)
    body = "\n".join(buffer).strip()
    if body:
        sections.append((title, body))
    return sections


def pack_text(body: str, max_chars: int = 800) -> list[str]:
    """Group paragraphs into pieces of at most max_chars characters."""
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", body) if p.strip()]

    chunks: list[str] = []
    current = ""
    for para in paragraphs:
        if len(para) > max_chars:
            # A very long paragraph is split hard. Rare in these docs, but kept as a safety net.
            for start in range(0, len(para), max_chars):
                piece = para[start : start + max_chars]
                if current:
                    chunks.append(current)
                    current = ""
                chunks.append(piece)
            continue
        if current and len(current) + len(para) + 2 > max_chars:
            chunks.append(current)
            current = para
        else:
            current = f"{current}\n\n{para}" if current else para
    if current:
        chunks.append(current)
    return chunks


def chunk_document(path: Path, max_chars: int = 800) -> list[Chunk]:
    text = path.read_text(encoding="utf-8")
    chunks = []
    for title, body in split_sections(text):
        for i, piece in enumerate(pack_text(body, max_chars)):
            chunks.append(Chunk(source=path.name, section=title, index=i, text=piece))
    return chunks
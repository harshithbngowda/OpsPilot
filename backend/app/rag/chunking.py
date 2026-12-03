"""Heading-aware Markdown and plain-text chunking with overlap."""

from __future__ import annotations

import re
from dataclasses import dataclass

HEADING_RE = re.compile(r"^(#{1,4})\s+(.+?)\s*$")


@dataclass(frozen=True)
class TextChunk:
    chunk_index: int
    section_title: str | None
    content: str


def chunk_text(
    text: str,
    chunk_size: int = 800,
    chunk_overlap: int = 120,
) -> list[TextChunk]:
    """Split text into bounded overlapping chunks while preserving Markdown section headings."""
    if chunk_size < 100:
        raise ValueError("chunk_size must be at least 100 characters.")
    if chunk_overlap < 0 or chunk_overlap >= chunk_size:
        raise ValueError("chunk_overlap must be >= 0 and < chunk_size.")

    cleaned = text.replace("\r\n", "\n").strip()
    if not cleaned:
        return []

    # Group lines into sections by Markdown headings
    sections: list[tuple[str | None, str]] = []
    current_heading: str | None = None
    buffer: list[str] = []

    for line in cleaned.split("\n"):
        match = HEADING_RE.match(line)
        if match:
            if buffer:
                body = "\n".join(buffer).strip()
                if body:
                    sections.append((current_heading, body))
                buffer = []
            current_heading = match.group(2).strip()
            buffer.append(line)
        else:
            buffer.append(line)

    if buffer:
        body = "\n".join(buffer).strip()
        if body:
            sections.append((current_heading, body))

    chunks: list[TextChunk] = []
    idx = 0
    step = chunk_size - chunk_overlap

    for heading, section_body in sections:
        if len(section_body) <= chunk_size:
            chunks.append(TextChunk(chunk_index=idx, section_title=heading, content=section_body))
            idx += 1
            continue

        start = 0
        while start < len(section_body):
            end = min(start + chunk_size, len(section_body))
            slice_text = section_body[start:end].strip()
            if slice_text:
                chunks.append(TextChunk(chunk_index=idx, section_title=heading, content=slice_text))
                idx += 1
            if end >= len(section_body):
                break
            start += step

    return chunks

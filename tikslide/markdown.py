"""Assemble the structured result into clean, readable Markdown."""
from typing import List, Optional


def build(
    *,
    title: str = "",
    url: str = "",
    author: str = "",
    slides: Optional[List[str]] = None,
    transcript: str = "",
    provider: str = "",
    degraded: bool = False,
) -> str:
    slides = slides or []
    head = (title or "TikTok slideshow").strip()
    lines = [f"# {head}", ""]

    meta = []
    if url:
        meta.append(f"Source: {url}")
    if author:
        meta.append(f"@{author.lstrip('@')}")
    meta.append(f"{len(slides)} slide" + ("s" if len(slides) != 1 else ""))
    lines.append("> " + "  ·  ".join(meta))
    lines.append("")

    for i, text in enumerate(slides, 1):
        lines.append(f"## Slide {i}")
        body = (text or "").strip()
        lines.append(body if body else "_(no text on this slide)_")
        lines.append("")

    if transcript and transcript.strip():
        lines.append("## Audio")
        lines.append(transcript.strip())
        lines.append("")

    footer = []
    if provider:
        footer.append(f"OCR: {provider}")
    if degraded:
        footer.append("audio-only fallback (no OCR)")
    footer.append("made with tikslide")
    lines.append("---")
    lines.append("<sub>" + " · ".join(footer) + "</sub>")
    lines.append("")

    return "\n".join(lines).rstrip() + "\n"

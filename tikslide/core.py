"""Orchestrate: tikwm fetch -> download slides -> per-slide OCR -> Markdown."""
import os
import shutil
import tempfile
from dataclasses import dataclass, field
from typing import Callable, List

from . import markdown, providers, tikwm


class TikslideError(RuntimeError):
    """Base error for tikslide."""


class NotASlideshowError(TikslideError):
    """The URL is not a TikTok photo/slideshow post (no images found)."""


@dataclass
class Slideshow:
    url: str
    title: str = ""
    author: str = ""
    language: str = ""
    slides: List[str] = field(default_factory=list)
    transcript: str = ""
    provider: str = ""
    degraded: bool = False

    def to_markdown(self) -> str:
        return markdown.build(
            title=self.title, url=self.url, author=self.author, slides=self.slides,
            transcript=self.transcript, provider=self.provider, degraded=self.degraded)

    def to_dict(self) -> dict:
        return {
            "url": self.url, "title": self.title, "author": self.author,
            "language": self.language, "slides": self.slides,
            "audio_transcript": self.transcript, "provider": self.provider,
            "degraded": self.degraded, "n_slides": len(self.slides),
        }


def slideshow_to_data(
    url: str,
    *,
    max_images: int = 25,
    with_audio: bool = True,
    keep: bool = False,
    fetch: Callable[..., tikwm.Carousel] = tikwm.fetch,
    extract: Callable[..., providers.Extraction] = providers.extract,
) -> Slideshow:
    """Fetch + OCR a TikTok photo slideshow and return a :class:`Slideshow`.

    ``fetch`` and ``extract`` are injectable for testing.
    """
    car = fetch(url)
    if not car.image_urls:
        raise NotASlideshowError(
            "No images found — is this a TikTok *photo* (slideshow) post? "
            "Regular videos aren't supported by tikslide.")

    tmp = tempfile.mkdtemp(prefix="tikslide_")
    try:
        image_paths: List[str] = []
        for i, iu in enumerate(car.image_urls[:max_images]):
            dest = os.path.join(tmp, f"img_{i:03d}.jpg")
            try:
                tikwm.download(iu, dest)
                image_paths.append(dest)
            except Exception:
                pass
        if not image_paths:
            raise TikslideError("Could not download any slide images (tikwm media URLs failed).")

        audio_path = None
        if with_audio and car.audio_url:
            try:
                audio_path = tikwm.download(car.audio_url, os.path.join(tmp, "audio.mp3"))
            except Exception:
                audio_path = None

        ex = extract(image_paths, audio_path)

        slides = list(ex.slides or [])
        # Keep a stable 1:1 map with the slides we actually downloaded.
        if len(slides) < len(image_paths):
            slides += [""] * (len(image_paths) - len(slides))
        slides = slides[: len(image_paths)]

        return Slideshow(
            url=url, title=car.title, author=car.author, language=ex.language,
            slides=slides, transcript=ex.transcript, provider=ex.provider,
            degraded=ex.degraded)
    finally:
        if not keep:
            shutil.rmtree(tmp, ignore_errors=True)


def slideshow_to_markdown(url: str, **kw) -> str:
    """Convenience: return the Markdown for a TikTok photo slideshow URL."""
    return slideshow_to_data(url, **kw).to_markdown()

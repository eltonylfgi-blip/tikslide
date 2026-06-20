import pytest

from tikslide import core
from tikslide.providers import Extraction
from tikslide.tikwm import Carousel


def _fake_fetch(images, audio="", title="T", author="a"):
    def _f(url):
        return Carousel(image_urls=images, audio_url=audio, title=title, author=author)
    return _f


def _fake_extract(image_paths, audio_path=None):
    return Extraction(
        language="en",
        slides=[f"slide {i}" for i in range(len(image_paths))],
        transcript="the audio" if audio_path else "",
        provider="fake")


def test_not_a_slideshow_raises():
    with pytest.raises(core.NotASlideshowError):
        core.slideshow_to_data("u", fetch=_fake_fetch([]), extract=_fake_extract)


def test_happy_path(monkeypatch):
    # avoid real downloads: write empty files
    monkeypatch.setattr(core.tikwm, "download",
                        lambda url, dest, **k: (open(dest, "wb").close(), dest)[1])
    show = core.slideshow_to_data(
        "u", fetch=_fake_fetch(["i1", "i2", "i3"], audio="m.mp3"), extract=_fake_extract)
    assert show.title == "T"
    assert show.author == "a"
    assert len(show.slides) == 3
    assert show.transcript == "the audio"
    md = show.to_markdown()
    assert "## Slide 3" in md
    assert "## Audio" in md


def test_slides_padded_to_downloaded_count(monkeypatch):
    monkeypatch.setattr(core.tikwm, "download",
                        lambda url, dest, **k: (open(dest, "wb").close(), dest)[1])

    def short_extract(image_paths, audio_path=None):
        return Extraction(slides=["only one"], provider="fake")  # fewer than images

    show = core.slideshow_to_data(
        "u", fetch=_fake_fetch(["i1", "i2"]), extract=short_extract)
    assert len(show.slides) == 2  # padded to match downloaded slides
    assert show.slides[0] == "only one" and show.slides[1] == ""

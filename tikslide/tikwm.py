"""Minimal client for the public tikwm endpoint.

This is what handles the TikTok ``/photo/`` carousel URLs that ``yt-dlp`` rejects.
Pure stdlib (urllib). The network calls are injectable so the logic is testable
without hitting the network.
"""
import json
import time
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from typing import Callable, List

_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
)
_API = "https://www.tikwm.com/api/?hd=1&url="


class TikwmError(RuntimeError):
    """tikwm could not resolve the post (rate limit, down, private, not found...)."""


@dataclass
class Carousel:
    image_urls: List[str]
    audio_url: str = ""
    title: str = ""
    author: str = ""
    raw: dict = field(default_factory=dict)


def _default_get_json(url: str, *, timeout: int = 30) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": _UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def fetch(
    url: str,
    *,
    retries: int = 3,
    get_json: Callable[..., dict] = _default_get_json,
    sleep: Callable[[float], None] = time.sleep,
) -> Carousel:
    """Resolve a TikTok post via tikwm and return a :class:`Carousel`.

    Short links (``vt.tiktok.com``) and ``/photo/`` URLs are handled by tikwm itself.
    ``get_json`` and ``sleep`` are injectable for testing.
    """
    api = _API + urllib.parse.quote(url, safe="")
    last = ""
    for attempt in range(retries):
        try:
            data = get_json(api)
        except Exception as e:  # network / JSON
            last = str(e)
            sleep(3 * (attempt + 1))
            continue
        if data.get("code") == 0 and data.get("data"):
            d = data["data"]
            author = d.get("author") or {}
            return Carousel(
                image_urls=list(d.get("images") or []),
                audio_url=d.get("music") or "",
                title=d.get("title") or "",
                author=author.get("unique_id") or author.get("nickname") or "",
                raw=d,
            )
        last = f"code={data.get('code')} msg={data.get('msg')}"
        sleep(3 * (attempt + 1))
    raise TikwmError(f"tikwm could not resolve the post after {retries} tries ({last})")


def download(url: str, dest: str, *, timeout: int = 90) -> str:
    """Download a media URL to ``dest`` with stdlib urllib. Returns ``dest``."""
    req = urllib.request.Request(
        url, headers={"User-Agent": _UA, "Referer": "https://www.tiktok.com/"}
    )
    with urllib.request.urlopen(req, timeout=timeout) as r, open(dest, "wb") as fh:
        fh.write(r.read())
    return dest

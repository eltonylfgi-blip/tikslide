import pytest

from tikslide import tikwm


def test_fetch_parses_carousel():
    payload = {"code": 0, "data": {
        "images": ["a.jpg", "b.jpg"], "music": "m.mp3",
        "title": "My caption", "author": {"unique_id": "joe", "nickname": "Joe"}}}
    car = tikwm.fetch("u", get_json=lambda url, **k: payload, sleep=lambda s: None)
    assert car.image_urls == ["a.jpg", "b.jpg"]
    assert car.audio_url == "m.mp3"
    assert car.title == "My caption"
    assert car.author == "joe"


def test_fetch_raises_on_error_code():
    with pytest.raises(tikwm.TikwmError):
        tikwm.fetch("u", retries=2,
                    get_json=lambda url, **k: {"code": -1, "msg": "nope"},
                    sleep=lambda s: None)


def test_fetch_retries_then_raises_on_network():
    calls = {"n": 0}

    def boom(url, **k):
        calls["n"] += 1
        raise OSError("network down")

    with pytest.raises(tikwm.TikwmError):
        tikwm.fetch("u", retries=3, get_json=boom, sleep=lambda s: None)
    assert calls["n"] == 3

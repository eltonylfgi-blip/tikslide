"""Vision / transcription providers.

Per-slide OCR (+ audio transcript). Tries Gemini -> Groq -> OpenRouter for OCR;
faster-whisper (local) is the audio fallback. Heavy SDKs are imported lazily so
``import tikslide`` works with only the stdlib present.
"""
import base64
import json
import os
import time
from dataclasses import dataclass
from typing import List, Optional

_OCR_PROMPT = (
    "You are an OCR + transcription engine for TikTok photo slideshows.\n"
    "You receive the slide images IN ORDER, optionally followed by the audio.\n"
    "Return ONLY valid JSON with this exact shape:\n"
    "{\n"
    '  "language": "ISO code of the dominant language, e.g. \'en\' or \'es\'",\n'
    '  "slides": ["verbatim on-screen text of slide 1", "verbatim text of slide 2", "..."],\n'
    '  "audio_transcript": "verbatim transcript of the spoken audio, or \'\' if none/instrumental"\n'
    "}\n"
    "Rules:\n"
    "- One array entry per image, in the SAME order. Verbatim on-screen text only; "
    "use an empty string for a slide with no text. Keep within-slide line breaks as \\n.\n"
    "- Do NOT summarize, translate, or add commentary.\n"
    "- Respond with ONLY the JSON, no markdown fences."
)

_GEMINI_MODELS = ("gemini-2.5-flash", "gemini-2.0-flash-001")


@dataclass
class Extraction:
    language: str = ""
    slides: Optional[List[str]] = None
    transcript: str = ""
    provider: str = ""
    degraded: bool = False  # audio-only (OCR was skipped)


def _loads_lenient(txt: str) -> dict:
    txt = (txt or "").strip()
    if txt.startswith("```"):
        txt = txt.strip("`")
        txt = txt[txt.find("{"):]
    return json.loads(txt)


def _to_extraction(data: dict, provider: str) -> Extraction:
    return Extraction(
        language=data.get("language", "") or "",
        slides=list(data.get("slides") or []),
        transcript=data.get("audio_transcript", "") or "",
        provider=provider,
    )


# ----------------------------------------------------------------------------- Gemini
def _gemini_keys() -> List[str]:
    keys: List[str] = []
    for n in ("GEMINI_API_KEY", "GEMINI_API_KEY_2", "GEMINI_API_KEY_3",
              "GEMINI_API_KEY_4", "GEMINI_API_KEY_5"):
        v = (os.environ.get(n) or "").strip()
        if v and v not in keys:
            keys.append(v)
    return keys


def _wait_active(client, f, tries: int = 30):
    for _ in range(tries):
        state = getattr(getattr(f, "state", None), "name", str(getattr(f, "state", "")))
        if state == "ACTIVE":
            return f
        if state == "FAILED":
            raise RuntimeError("gemini failed processing an upload")
        time.sleep(1)
        f = client.files.get(name=f.name)
    return f


def _gemini(image_paths: List[str], audio_path: Optional[str]) -> Extraction:
    from google import genai
    from google.genai import types

    keys = _gemini_keys()
    if not keys:
        raise RuntimeError("no GEMINI_API_KEY in environment")
    cfg = types.GenerateContentConfig(response_mime_type="application/json")
    last = None
    for ki, key in enumerate(keys, 1):
        client = genai.Client(api_key=key)
        uploaded = []
        try:
            for p in image_paths:
                uploaded.append(_wait_active(client, client.files.upload(file=p)))
            if audio_path:
                uploaded.append(_wait_active(client, client.files.upload(file=audio_path)))
            for model in _GEMINI_MODELS:
                try:
                    resp = client.models.generate_content(
                        model=model, contents=[_OCR_PROMPT] + uploaded, config=cfg)
                    return _to_extraction(_loads_lenient(resp.text), f"gemini:{model}")
                except Exception as e:  # quota / transient / parse -> next model/key
                    last = e
        except Exception as e:
            last = e
        finally:
            for f in uploaded:
                try:
                    client.files.delete(name=f.name)
                except Exception:
                    pass
    raise RuntimeError(f"gemini failed on all keys/models: {last}")


# ----------------------------------------------------- Groq / OpenRouter (OpenAI-compat)
def _data_url(path: str) -> str:
    ext = os.path.splitext(path)[1].lower().lstrip(".")
    mt = "jpeg" if ext in ("jpg", "jpeg") else (ext or "jpeg")
    with open(path, "rb") as fh:
        b = base64.b64encode(fh.read()).decode("ascii")
    return f"data:image/{mt};base64,{b}"


def _openai_compat(endpoint: str, key: str, model: str, image_paths: List[str],
                   extra_headers: Optional[dict] = None) -> dict:
    import httpx

    content = [{"type": "text", "text": _OCR_PROMPT}]
    for p in image_paths:
        content.append({"type": "image_url", "image_url": {"url": _data_url(p)}})
    headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
    if extra_headers:
        headers.update(extra_headers)
    body = {
        "model": model,
        "messages": [{"role": "user", "content": content}],
        "temperature": 0.1,
        "response_format": {"type": "json_object"},
    }
    r = httpx.post(endpoint, headers=headers, json=body, timeout=180)
    r.raise_for_status()
    return _loads_lenient(r.json()["choices"][0]["message"]["content"])


def _groq(image_paths: List[str]) -> Extraction:
    key = (os.environ.get("GROQ_API_KEY") or "").strip()
    if not key:
        raise RuntimeError("no GROQ_API_KEY")
    model = os.environ.get("GROQ_VISION_MODEL", "meta-llama/llama-4-scout-17b-16e-instruct")
    data = _openai_compat("https://api.groq.com/openai/v1/chat/completions", key, model, image_paths)
    return _to_extraction(data, f"groq:{model}")


def _openrouter(image_paths: List[str]) -> Extraction:
    key = (os.environ.get("OPENROUTER_API_KEY") or "").strip()
    if not key:
        raise RuntimeError("no OPENROUTER_API_KEY")
    model = os.environ.get("OPENROUTER_VISION_MODEL", "google/gemini-2.0-flash-exp:free")
    data = _openai_compat(
        "https://openrouter.ai/api/v1/chat/completions", key, model, image_paths,
        extra_headers={"HTTP-Referer": "https://github.com/eltonylfgi-blip/tikslide", "X-Title": "tikslide"})
    return _to_extraction(data, f"openrouter:{model}")


# --------------------------------------------------------------- Whisper (local audio)
def _whisper(audio_path: str):
    from faster_whisper import WhisperModel

    model = WhisperModel(os.environ.get("WHISPER_MODEL", "small"), device="cpu", compute_type="int8")
    segs, info = model.transcribe(audio_path, beam_size=5)
    text = " ".join(s.text.strip() for s in segs).strip()
    return (info.language or ""), text


# ---------------------------------------------------------------------------- orchestrate
def extract(image_paths: List[str], audio_path: Optional[str] = None) -> Extraction:
    """Per-slide OCR (+ audio). Returns an :class:`Extraction`.

    Order: Gemini -> Groq -> OpenRouter for OCR. If OCR works but produced no audio
    transcript, fills it with local Whisper (if installed). If every OCR provider
    fails, falls back to audio-only Whisper (``degraded=True``). Raises if all fail.
    """
    errors: List[str] = []
    for fn in (lambda: _gemini(image_paths, audio_path),
               lambda: _groq(image_paths),
               lambda: _openrouter(image_paths)):
        try:
            ex = fn()
        except Exception as e:
            errors.append(str(e))
            continue
        if ex.slides:
            if not ex.transcript and audio_path:
                try:
                    lang, txt = _whisper(audio_path)
                    ex.transcript = txt
                    if not ex.language:
                        ex.language = lang
                except Exception:
                    pass
            return ex

    if audio_path:
        try:
            lang, txt = _whisper(audio_path)
            return Extraction(language=lang, slides=[""] * len(image_paths),
                              transcript=txt, provider="whisper-local", degraded=True)
        except Exception as e:
            errors.append(str(e))

    raise RuntimeError("all OCR/transcription providers failed: " + " | ".join(errors[:4]))

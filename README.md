# tikslide

**Read a TikTok photo slideshow as clean, per-slide Markdown text — in one command.**

`yt-dlp` can't read TikTok *photo* posts (`/photo/` carousels) — it returns `Unsupported URL`. `tikslide` does: it pulls every slide, OCRs the on-screen text **slide by slide, in order**, transcribes the audio, and writes one tidy Markdown file you can actually read, search, or feed to an LLM.

```bash
tikslide "https://www.tiktok.com/@user/photo/123..." -o post.md
```

```markdown
# UI/UX Principles — design tips
> Source: https://www.tiktok.com/@job.emmanuel.dev/photo/…  ·  @job.emmanuel.dev  ·  5 slides

## Slide 1
UI/UX Principles
Design better products people actually enjoy using.

## Slide 2
01. Simplicity
Remove unnecessary elements. Focus only on what helps users complete their task faster.

## Slide 3
Clean Interface … Cluttered Interface … Less friction = better experience.

## Slide 4
02. Consistency
Use the same colors, spacing, typography, and button styles throughout your product.

## Slide 5
03. Visual Hierarchy
Guide users naturally by making the most important information stand out first.
```

> Most tools that touch TikTok photo posts just dump the raw images as files. `tikslide` answers the question you actually have: **what does the slideshow *say*?**

---

## Install

```bash
pipx install tikslide        # or: pip install tikslide
```

You need **one** free vision API key (Gemini's free tier is plenty). Set it once:

```bash
export GEMINI_API_KEY="..."        # Windows: setx GEMINI_API_KEY "..."
```

Get a free key at <https://aistudio.google.com/apikey>.

## Usage

```bash
tikslide "<tiktok photo url>"                # print Markdown to stdout
tikslide "<url>" -o post.md                  # write to a file
tikslide "<url>" --json                      # structured JSON instead of Markdown
tikslide "<url>" --no-audio                  # skip the audio transcript
tikslide "<url>" --max-images 10             # cap slides (default 25)
```

Short links (`https://vt.tiktok.com/...`) work too — they're resolved automatically.

| Flag | Default | What it does |
|------|---------|--------------|
| `-o, --out` | stdout | Write the result to a file |
| `--json` | off | Emit structured JSON (`language`, `slides[]`, `audio_transcript`, meta) |
| `--no-audio` | off | Don't fetch / transcribe the audio track |
| `--max-images` | 25 | Maximum slides to process |
| `--keep` | off | Keep the downloaded media (debug) |

## Why this exists

TikTok "photo mode" posts (carousels of images with text + a sound) are everywhere — tips, recipes, threads, mini-essays — and they're a black box to the usual tooling:

- `yt-dlp <photo url>` → `ERROR: Unsupported URL`.
- Generic scrapers → a folder of `.jpg`s with no text and no order.

`tikslide` gives you the **content**: the text on each slide, in order, plus the spoken audio, as one Markdown document. Perfect for notes, archiving, accessibility, or piping into an LLM.

## How it works

1. Fetches the carousel (images + audio + caption) via the public **tikwm** endpoint — this is what handles the `/photo/` URLs `yt-dlp` rejects.
2. Sends the slides **in order** to a vision model for per-slide OCR, and transcribes the audio.
3. Assembles a clean Markdown document (`## Slide 1`, `## Slide 2`, …, `## Audio`).

Providers, tried in order (first one with a key wins):

| Provider | Env var | Does |
|----------|---------|------|
| Google Gemini | `GEMINI_API_KEY` (`_2`…`_5` to rotate) | OCR + audio (best, free tier) |
| Groq | `GROQ_API_KEY` | OCR fallback |
| OpenRouter | `OPENROUTER_API_KEY` | OCR fallback |
| faster-whisper (local) | — (`pip install tikslide[whisper]`) | audio fallback, offline |

## Limitations & honesty

- **`tikwm` is a free, third-party, unaffiliated service.** It's not run by this project and can rate-limit or go down. `tikslide` retries and fails cleanly, but it can't promise uptime it doesn't control.
- OCR quality depends on the vision model and on legible slides.
- This is for **reading public content you have the right to read** (notes, accessibility, research). Respect TikTok's Terms and creators' rights; don't republish others' work as your own.

## Develop

```bash
pip install -e ".[dev]"
pytest
```

## License

MIT — see [LICENSE](LICENSE). `tikslide` only orchestrates public APIs and your own vision-model key; it bundles no third-party code.

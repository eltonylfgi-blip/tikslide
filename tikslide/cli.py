"""Command-line interface for tikslide."""
import argparse
import json
import sys
from typing import Optional, Sequence

from . import __version__
from .core import NotASlideshowError, TikslideError, slideshow_to_data


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(
        prog="tikslide",
        description="Read a TikTok photo slideshow (carousel) as clean, per-slide Markdown.")
    ap.add_argument("url", help="TikTok photo/slideshow URL (short vt.tiktok.com links work too)")
    ap.add_argument("-o", "--out", default=None, help="write to this file instead of stdout")
    ap.add_argument("--json", action="store_true", help="emit structured JSON instead of Markdown")
    ap.add_argument("--no-audio", action="store_true", help="skip the audio track")
    ap.add_argument("--max-images", type=int, default=25, help="max slides to process (default 25)")
    ap.add_argument("--keep", action="store_true", help="keep downloaded media (debug)")
    ap.add_argument("--version", action="version", version=f"tikslide {__version__}")
    args = ap.parse_args(argv)

    try:
        show = slideshow_to_data(
            args.url, max_images=args.max_images, with_audio=not args.no_audio, keep=args.keep)
    except NotASlideshowError as e:
        print(f"tikslide: {e}", file=sys.stderr)
        return 3
    except TikslideError as e:
        print(f"tikslide: {e}", file=sys.stderr)
        return 1
    except Exception as e:  # provider / unexpected
        print(f"tikslide: error: {e}", file=sys.stderr)
        return 1

    out = (json.dumps(show.to_dict(), ensure_ascii=False, indent=2)
           if args.json else show.to_markdown())

    if args.out:
        text = out if out.endswith("\n") else out + "\n"
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(text)
        print(f"wrote {args.out}  ({len(show.slides)} slides)", file=sys.stderr)
    else:
        sys.stdout.write(out if out.endswith("\n") else out + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

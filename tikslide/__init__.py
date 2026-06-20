"""tikslide — read a TikTok photo slideshow (carousel) as clean, per-slide Markdown."""
from .core import (
    slideshow_to_markdown,
    slideshow_to_data,
    Slideshow,
    TikslideError,
    NotASlideshowError,
)

__version__ = "0.1.0"
__all__ = [
    "slideshow_to_markdown",
    "slideshow_to_data",
    "Slideshow",
    "TikslideError",
    "NotASlideshowError",
    "__version__",
]

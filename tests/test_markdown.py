from tikslide import markdown


def test_build_basic():
    md = markdown.build(
        title="Hi there", url="http://x", author="bob",
        slides=["first", "", "third"], transcript="hello world", provider="gemini:flash")
    assert md.startswith("# Hi there")
    assert "## Slide 1" in md and "## Slide 2" in md and "## Slide 3" in md
    assert "first" in md and "third" in md
    assert "_(no text on this slide)_" in md  # empty slide 2
    assert "## Audio" in md and "hello world" in md
    assert "@bob" in md
    assert "3 slides" in md
    assert "OCR: gemini:flash" in md
    assert md.endswith("\n")


def test_singular_slide_and_no_audio():
    md = markdown.build(slides=["only one"])
    assert "1 slide" in md and "1 slides" not in md
    assert "## Audio" not in md
    assert "TikTok slideshow" in md  # default title


def test_author_handle_normalized():
    md = markdown.build(author="@joe", slides=["x"])
    assert "@joe" in md and "@@joe" not in md

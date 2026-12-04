"""highlight_region self-check."""
from io import BytesIO

import pytest
from PIL import Image, UnidentifiedImageError
from pageindex.imaging import highlight_region


def test_highlight_region_draws_on_image():
    img = Image.new("RGB", (500, 2000), "white")
    result = highlight_region(img, [100, 200, 300, 400])
    assert isinstance(result, Image.Image)
    assert result.size == (500, 2000)
    assert result.getpixel((75, 700)) != (255, 255, 255)
    assert result.getpixel((300, 300)) == (255, 255, 255)


@pytest.mark.parametrize("image_format", ["JPEG", "PNG"])
def test_highlight_region_accepts_bytes(image_format):
    img = Image.new("RGB", (500, 500), "white")
    buf = BytesIO()
    img.save(buf, image_format)
    result = highlight_region(buf.getvalue(), [0, 0, 500, 500], scale=500)
    assert isinstance(result, Image.Image)


@pytest.mark.parametrize("image_format", ["GIF", "TIFF"])
def test_highlight_region_rejects_other_byte_formats(image_format):
    img = Image.new("RGB", (20, 20), "white")
    buf = BytesIO()
    img.save(buf, image_format)
    with pytest.raises(UnidentifiedImageError):
        highlight_region(buf.getvalue(), [0, 0, 10, 10], scale=20)


def test_highlight_region_invalid_bbox():
    img = Image.new("RGB", (100, 100), "white")
    with pytest.raises(ValueError, match="Invalid bbox"):
        highlight_region(img, [300, 200, 100, 400])
    with pytest.raises(ValueError, match="Invalid bbox"):
        highlight_region(img, [0, 0, 1001, 500])
    with pytest.raises(ValueError, match="Invalid bbox"):
        highlight_region(img, [0, 0, 500, 500], scale=0)

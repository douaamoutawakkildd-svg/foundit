"""Photo processing: any size or orientation in, a small JPEG out (NFR-06: at most 1 MB)."""
import io

from PIL import Image, ImageOps

from ..catalog import COLOURS
from ..config import MAX_PHOTO_BYTES

MAX_SIDE = 1100


class BadPhoto(ValueError):
    pass


def compress(raw: bytes) -> bytes:
    try:
        im = Image.open(io.BytesIO(raw))
        im = ImageOps.exif_transpose(im)          # phone photos taken sideways
    except Exception as e:  # noqa: BLE001
        raise BadPhoto("This file is not a photo FoundIt can open. Use a JPG or PNG.") from e
    if im.mode in ("RGBA", "LA", "P"):
        im = im.convert("RGBA")
        bg = Image.new("RGB", im.size, "white")
        bg.paste(im, mask=im.split()[-1])
        im = bg
    else:
        im = im.convert("RGB")
    im.thumbnail((MAX_SIDE, MAX_SIDE))
    quality = 85
    while True:
        out = io.BytesIO()
        im.save(out, "JPEG", quality=quality, optimize=True)
        data = out.getvalue()
        if len(data) <= min(MAX_PHOTO_BYTES, 450_000) or quality <= 35:
            return data
        quality -= 10


def _hex(h: str) -> tuple[int, int, int]:
    return int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16)


_PALETTE = [(c[0], _hex(c[1])) for c in COLOURS]


def _nearest(rgb) -> str:
    return min(_PALETTE, key=lambda p: sum((a - b) ** 2 for a, b in zip(p[1], rgb)))[0]


def estimate_colour(jpeg: bytes) -> str:
    """Free colour guess without AI: vote of the centre pixels, ignoring the background.

    The background colour is taken from the border of the photo, and centre pixels that
    look like the background are not counted.
    """
    im = Image.open(io.BytesIO(jpeg)).convert("RGB").resize((48, 48))
    px = im.load()
    border = [px[x, y] for x in range(48) for y in (0, 47)] + [px[x, y] for x in (0, 47) for y in range(48)]
    bg_name = max(set(map(_nearest, border)), key=list(map(_nearest, border)).count)
    votes: dict[str, int] = {}
    for x in range(12, 36):
        for y in range(12, 36):
            name = _nearest(px[x, y])
            if name != bg_name:
                votes[name] = votes.get(name, 0) + 1
    if not votes:
        return bg_name
    return max(votes, key=votes.get)

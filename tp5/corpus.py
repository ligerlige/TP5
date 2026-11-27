import base64
import binascii
import io
import json
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path

DATA = Path(__file__).with_name("data")
MAX_IMAGE_BYTES = 2_000_000


def normalize(text):
    decomposed = unicodedata.normalize("NFKD", text.casefold())
    return "".join(char for char in decomposed if not unicodedata.combining(char))


@dataclass(frozen=True)
class Passage:
    manuel: str
    page: int
    figure: str | None
    image: str | None
    pictogramme: str
    mots: list[str]
    passage: str

    def source(self):
        return {
            "manuel": self.manuel, "page": self.page, "figure": self.figure,
            "image": self.image, "passage": self.passage,
        }


def passages():
    return [Passage(**row) for row in json.loads(
        (DATA / "manuel_px200.json").read_text(encoding="utf-8")
    )]


def search(query, *, limit=3):
    query = normalize(query)
    models = re.findall(r"\b[a-z]{1,8}[- ]?\d{3,5}\b", query)
    if any(re.sub(r"[- ]", "", model) != "px200" for model in models):
        return []
    scores = [(sum(bool(re.search(r"\b" + re.escape(word) + r"\b", query))
                   for word in item.mots), item) for item in passages()]
    scores.sort(key=lambda pair: pair[0], reverse=True)
    return [item for score, item in scores if score > 0][:limit]


def read_image(value):
    from PIL import Image, ImageOps

    if len(value) > (4 * MAX_IMAGE_BYTES // 3 + 8):
        raise ValueError("Image trop volumineuse.")
    try:
        raw = base64.b64decode(value, validate=True)
        if len(raw) > MAX_IMAGE_BYTES:
            raise ValueError("Image trop volumineuse.")
        with Image.open(io.BytesIO(raw), formats=("PNG", "JPEG", "WEBP")) as image:
            if image.width * image.height > 16_000_000:
                raise ValueError("Trop de pixels.")
            return ImageOps.exif_transpose(image).convert("RGB")
    except (OSError, binascii.Error, Image.DecompressionBombError) as exc:
        raise ValueError("Image illisible.") from exc


def match_fixture(image, candidates):
    from PIL import Image, ImageChops

    for item in candidates:
        with Image.open(DATA / item.image) as figure:
            if image.size == figure.size and ImageChops.difference(
                image, figure.convert("RGB")
            ).getbbox() is None:
                return item
    return None

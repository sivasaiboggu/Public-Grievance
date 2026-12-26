"""Fetch the pinned general-purpose MobileNet backbone once at setup, never per request."""

import hashlib
from pathlib import Path
from urllib.request import urlopen

from app.ml.civic import BACKBONE_SHA, WEIGHTS

URL = "https://media.githubusercontent.com/media/onnx/models/main/validated/vision/classification/mobilenet/model/mobilenetv2-7.onnx"


def install(target: Path):
    if target.is_file() and hashlib.sha256(target.read_bytes()).hexdigest() == BACKBONE_SHA:
        return
    with urlopen(URL, timeout=90) as response:
        data = response.read(16_000_000)
    if hashlib.sha256(data).hexdigest() != BACKBONE_SHA:
        raise ValueError("MobileNet download failed integrity check")
    temp = target.with_suffix(".part")
    temp.write_bytes(data)
    temp.replace(target)


if __name__ == "__main__":
    install(WEIGHTS / "mobile.onnx")

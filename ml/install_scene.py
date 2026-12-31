"""Prepare a local review bundle without changing any runtime switches."""

import hashlib
from pathlib import Path

import requests
from app.config import get_settings
from app.ml.scene import HEAD_SHA, VISION_SHA, load
from semantic_photo import REV


def install():
    settings = get_settings()
    if settings.environment != "development" or settings.citizen_photo_hint_enabled:
        raise ValueError("Use development with resident hints disabled")
    dest = Path(settings.ml_assets_dir) / "scene"
    dest.mkdir(parents=True, exist_ok=True)
    for name, digest in [
        ("clip_heads.npy", HEAD_SHA),
        ("vision_model_quantized.onnx", VISION_SHA),
    ]:
        target = dest / name
        if target.exists():
            if hashlib.sha256(target.read_bytes()).hexdigest() != digest:
                raise ValueError(f"Unexpected existing file {target}")
            continue
        source = (
            Path("ml") / name
            if name.endswith(".npy")
            else Path("checkpoints/clip") / name
        )
        if source.exists():
            data = source.read_bytes()
        else:
            if name.endswith(".npy"):
                raise FileNotFoundError(source)
            response = requests.get(
                f"https://huggingface.co/Xenova/clip-vit-base-patch32/resolve/{REV}/onnx/{name}",
                timeout=180,
            )
            response.raise_for_status()
            data = response.content
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError(name)
        with target.open("xb") as out:
            out.write(data)
    load(dest)
    print("Verified scene bundle", dest)


if __name__ == "__main__":
    install()

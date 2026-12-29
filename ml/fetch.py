"""Download pinned public inputs into a local, ignored directory."""

import argparse
import hashlib
import shutil
import subprocess
import urllib.request
from pathlib import Path

HF = "https://huggingface.co"
MINILM = (
    HF
    + "/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2/resolve/e8f8c211226b894fcb81acc59f3b34ba3efd5f42/"
)
IRDID = "98b12608720a2903878176598a3c94cf4d5561b6"
SHA = {
    "garbage-object-detection-test.zip": "31e66c695f3e5a32891a18a60231dfcbf80087af9c7671ac68a260360584b0ab",
    "garbage-object-detection-valid.zip": "1d9dbe38f5d291ccd33ee6981c12fe003aea37c0b2a43382ad2a7c492a09c3eb",
    "pothole-segmentation-test.zip": "0e172692af7847283bbb6e627be3a270c481e32373376013f272f9070e2f54c9",
    "pothole-segmentation-train.zip": "2d6f8d27ccaff5ed1d3b97b1d8fc3ef3d99dedee860bdbd8b0d5658871dee2f7",
    "pothole-segmentation-valid.zip": "85a1cef607029b91b86fb506af9541f609cb347d81ff95f00253a5cf967b769d",
    "model_quint8_avx2.onnx": "98a01d88b7de996cdea58c32ca71208c09968d143798814b2ea09d3439dc334f",
    "tokenizer.json": "2c3387be76557bd40970cec13153b3bbf80407865484b209e655e5e4729076b8",
}


def fetch(url, path):
    def valid(file):
        with file.open("rb") as stream:
            return hashlib.file_digest(stream, "sha256").hexdigest() == SHA[path.name]

    if path.exists() and valid(path):
        return
    print("Downloading", path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".partial")
    with urllib.request.urlopen(url, timeout=180) as response, tmp.open("wb") as output:
        shutil.copyfileobj(response, output)
    if not valid(tmp):
        raise ValueError(f"Checksum mismatch for {path}")
    tmp.replace(path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--datasets",
        action="store_true",
        help="Fetch training sources instead of MiniLM",
    )
    args = parser.parse_args()
    if args.datasets:
        root = Path("datasets")
        root.mkdir(exist_ok=True)
        repo = root / "irdid"
        if not repo.exists():
            subprocess.run(
                [
                    "git",
                    "clone",
                    "https://github.com/ahs695/Indian-Road-Damage-Infrastructure-Dataset.git",
                    str(repo),
                ],
                check=True,
            )
            subprocess.run(
                ["git", "-C", str(repo), "checkout", "--detach", IRDID], check=True
            )
        if subprocess.check_output(
            ["git", "-C", str(repo), "rev-parse", "HEAD"], text=True
        ).strip() != IRDID or subprocess.check_output(
            ["git", "-C", str(repo), "status", "--porcelain"]
        ):
            raise RuntimeError("Expected a clean, pinned IRDID checkout")
        for filename in SHA:
            if filename.endswith(".zip"):
                name, split = filename.rsplit("-", 1)
                fetch(
                    f"{HF}/datasets/keremberke/{name}/resolve/main/data/{split}",
                    root / filename,
                )
    else:
        for filename in ["tokenizer.json", "onnx/model_quint8_avx2.onnx"]:
            fetch(MINILM + filename, Path("ml_assets/minilm") / Path(filename).name)

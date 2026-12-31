"""Collect unlabelled Indian street scenes for stress testing, never as verified negatives."""

import json
import re
from concurrent.futures import ThreadPoolExecutor

from collect_india import REPO, REV, ROOT, get, index
from PIL import Image


def fetch(row):
    path = row["path"].replace("labels", "images").replace(".txt", ".jpg")
    if not re.fullmatch(
        r"data/images/(train|valid|test)/shard_\d+/India_\d+\.jpg", path
    ):
        raise ValueError(path)
    out = ROOT / path
    if not out.exists():
        data = get(
            f"https://huggingface.co/datasets/{REPO}/resolve/{REV}/{path}"
        ).content
        out.parent.mkdir(parents=True, exist_ok=True)
        tmp = out.with_suffix(".part")
        tmp.write_bytes(data)
        with Image.open(tmp) as im:
            im.verify()
        tmp.replace(out)
    return out


def pool():
    ROOT.mkdir(parents=True, exist_ok=True)
    index()
    return [r for r in json.loads((ROOT / "index.json").read_text()) if not r["size"]]


if __name__ == "__main__":
    with ThreadPoolExecutor(10) as workers:
        for i, photo in enumerate(workers.map(fetch, pool()), 1):
            if i % 100 == 0:
                print(i, flush=True)
        print(i, "files")

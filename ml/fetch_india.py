"""Fetch the exact source subset used for india-research-1."""

import subprocess
from pathlib import Path

from fetch import HF, IRDID, fetch

ROOT = Path("datasets")


def main():
    ROOT.mkdir(exist_ok=True)
    repo = ROOT / "irdid"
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
    if (
        subprocess.check_output(
            ["git", "-C", str(repo), "rev-parse", "HEAD"], text=True
        ).strip()
        != IRDID
    ):
        raise RuntimeError("The local IRDID revision differs from the research run")
    for split in ["test", "valid"]:
        fetch(
            f"{HF}/datasets/keremberke/garbage-object-detection/resolve/main/data/{split}.zip",
            ROOT / f"garbage-object-detection-{split}.zip",
        )
    name = "efficientnet.pth"
    fetch(
        "https://download.pytorch.org/models/efficientnet_b0_rwightman-7f5810bc.pth",
        ROOT / name,
        {name: "7f5810bc96def8f7552d5b7e68d53c4786f81167d28291b21c0d90e1fca14934"},
    )


if __name__ == "__main__":
    main()

"""Small out-of-source probes. Requires Poppler's pdftoppm and the local ONNX export."""

import json
import subprocess
from io import BytesIO
from pathlib import Path

from app.ml.photo_classifier import run_photo_classification
from fetch import fetch

URL = (
    "https://www.greentribunal.gov.in/sites/default/files/news_updates/"
    "REPORT%20BY%20ENVIRONMENT%20DEPARTMENT%2C%20UP%20IN%20OA%20NO.%20593%20of%202017%20PARYAVARAN%20SURAKSHA%20SAMITI%20VS%20UOI.pdf"
)
path = Path("datasets/cleanup.pdf")
fetch(
    URL,
    path,
    {path.name: "d0859a962d3ceb8766b869f1c05ca71d9dfad6ae1562ee92f20721427e35776b"},
)
# Five labelled garbage removal examples on PDF page 53. Crop away the before/after titles.
pairs = [
    [(25, 113, 110, 171), (122, 113, 207, 171)],
    [(225, 113, 326, 171), (340, 120, 442, 171)],
    [(456, 115, 524, 172), (534, 115, 601, 172)],
    [(30, 228, 169, 299), (187, 228, 327, 299)],
    [(356, 228, 465, 303), (484, 228, 593, 303)],
]
rows = []
for pair in pairs:
    row = []
    for x, y, r, b in pair:
        data = subprocess.check_output(
            [
                "pdftoppm",
                "-f",
                "53",
                "-l",
                "53",
                "-singlefile",
                "-scale-to",
                "1860",
                "-x",
                str(3 * x),
                "-y",
                str(3 * y),
                "-W",
                str(3 * (r - x)),
                "-H",
                str(3 * (b - y)),
                "-png",
                str(path),
            ]
        )
        output = run_photo_classification(BytesIO(data))
        row.append(output["predictions"]["garbage_dumping"]["score"])
    rows.append(row)
photos = Path("apps/web/public/images/auth/source")
checks = {
    f.name: run_photo_classification(f)["flagged_categories"]
    for f in sorted(photos.glob("*.jpg"))
}
result = {"project_photos": checks, "cleanup_page_53_garbage_before_after": rows}
Path("ml/field_results.json").write_text(json.dumps(result, indent=2) + "\n")
print(result)

# Kochi civic portal and model card

[Desktop](previews/portal-desktop.png) · [Phone](previews/portal-mobile.png) · [Municipal audit](municipal-audit.json) · [Text results](../backend/app/ml/weights/text.json) · [Image results](../backend/app/ml/weights/vision.json)

## Using this branch

Use the [local quickstart](../README.md). Back up an existing database before running Alembic through 0006. Use the demo seed only in a disposable environment. Run `python -m app.ml.install` from backend to fetch the pinned ONNX MobileNetV2 backbone. Setup verifies its SHA-256. The Docker build includes this step. Requests use local inference. Missing assets leave manual reporting available. Existing per-class ONNX overrides in ml_assets take precedence, so use a clean model directory to reproduce the shipped results.

- Residents can choose a service, sign in, submit evidence or a safety explanation, save their reference and track the report. Text suggestions never change a selection. The updated Expo client includes draft hints. Use the responsive web app for the full review and research workflow.
- Reviewing officers can inspect unclear reports, compare text and photo hints and inspect before and after evidence. The review filter considers the latest 100 open, unreviewed records in the jurisdiction. Similarity uses perceptual hashes. A missing visual signal cannot prove repair. Field completion needs after evidence and returns the report to officer review. Once a review is recorded, outstanding issues prevent resolution. Officers record pending, partial, unresolved or resolved outcomes with a reason. Stale review revisions are rejected.
- Nearby reports remain candidates until an officer decides whether the issue is the same, different or recurring. Proximity alone cannot establish an incident. No incident model was fitted to unreviewed pairs.
- Research participation defaults to off. Only the reporting resident can change it. The jurisdiction administrator can export the latest consented category and reviewed outcomes. The export omits identifiers, locations, text, timestamps, images and notes. Withdrawal affects future exports. Past copies require separate handling. Labels alone cannot retrain the text or image models.

## Evidence and limits

The audit read 1,382,576 municipal rows. The 1,316,505 BBMP rows were used for category and status counts with 972 dates excluded by the 2020–2026 range check. The 50,000 NYC 311 rows included 39,530 response descriptions. Neither supplied supervised training targets. From 16,071 Bengaluru I Change My City records, the audit also produced 5,214 private candidate pairs within 100 metres and 90 days with the same subcategory. None received a human label in this run.

The text input uses title and description. Source subcategories supplied weak labels for 2,252 pothole, 3,360 garbage dump, 226 waterlogging and 57 manhole-related reports, including open drains. Other subcategories are negatives. We removed missing wards, very short inputs and repeated word sets. Of 15,008 examples, 11,807 trained the final model and 3,201 came from held-out wards. Five grouped folds within training provided out-of-ward predictions for selecting thresholds by F1. There is no separate fixed validation set for text. Each fold fits its own TF-IDF weights. The model uses hashed English words and issue cues. The table includes the deployed clause rules and a limited English negation filter. Phrases like “no potholes” are suppressed while “no manhole cover” remains a possible hazard. Complex denials and indirect wording can still cause errors. The source assigns one label per record, so this does not measure genuine multi-issue performance. No Malayalam model was evaluated.

The image pipeline used QR4Change, IRDID and the Bangladesh manhole set. It discarded 145 ambiguous square manhole examples and 1,348 visually similar images using 64-bit difference hashes, horizontal reflection and a distance cutoff of six. It retained 1,165 road, 706 garbage, 92 waterlogging, 214 manhole defect and 3,737 other images. The 5,914 images split into 3,784 training, 947 validation and 1,183 evaluation examples. MobileNetV2 is frozen. Four class-balanced logistic classifiers learn from its output features. The text model also has four independent classifiers. Thresholds are advisory and scores are uncalibrated.

| Category | Text positives in evaluation | Text F1 with clauses | Image positives in evaluation | Image F1 |
| --- | ---: | ---: | ---: | ---: |
| Road damage | 481 | 0.641 | 225 | 0.836 |
| Garbage dumping | 648 | 0.756 | 139 | 0.931 |
| Waterlogging | 44 | 0.217 | 20 | 0.842 |
| Manhole defect | 7 | 0.333 | 40 | 0.853 |

**Exploratory results.** Threshold strategy and clause rules were revised after initial evaluation. The same splits were reused. Related views of one incident may survive filtering because physical incident identifiers were unavailable. Source-specific backgrounds, single-class negatives and weak labels can bias results. Waterlogging is a pilot and manhole detection is experimental. Both have poor text precision. Keep manual review. Before field use, collect consented local examples, assign stable incident IDs, keep every view and recurrence of a site in one partition, adjudicate disagreements and evaluate once on untouched locations. A paired, independently verified outcome dataset is still needed for repair assessment.

## Sources and attribution

The image sources below use [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Images were decoded, resized, deduplicated, relabelled into the four categories plus background, and converted to features. The repository contains trained weights and aggregate counts only.

- [QR4Change v1](https://doi.org/10.17632/zndzygc3p3.1) by Yash Maske, Shubhankar Jakate, Chandrakant Thakare and Sakshi Lokhande.
- [Bangladesh manhole dataset v1](https://doi.org/10.17632/7zzcmv2wz7.1) by Md Mijanur Rahman, Sadia Afroz Munni, Fahmia Marzana Mim, Umaia Islam Athay, Md Shoeb Akter khan and Razin Hosssain Sagor. Only broken and uncovered covers map to defects. Good covers supply negatives.
- [Indian Road Damage & Infrastructure Dataset](https://github.com/ahs695/Indian-Road-Damage-Infrastructure-Dataset) © 2026 Indian Road Damage & Infrastructure Dataset Contributors.
- [Janaagraha I Change My City](https://registry.opendata.aws/ichangemycity/) via the Bengaluru analysis copy below, [BBMP citizen grievances](https://github.com/Vonter/bbmp-citizen-grievances) and [NYC Open Data](https://data.cityofnewyork.us/resource/erm2-nwe9). Check original terms and redact personal information before any sharing. A mirror's software licence does not establish rights to publish complaint descriptions.
- [FloodDET v2](https://doi.org/10.17632/px48m7vwvf.2) provided 300 images without usable class annotations in the retrieved archive. In a separate inference-only check on all 300 images, the model flagged waterlogging 89 times, road damage 85 times, garbage once and no category 156 times. Categories can overlap. These are prediction counts only. No ground truth was available to compute accuracy. [TACO](https://github.com/pedropro/TACO) metadata describes litter objects, which do not establish municipal dumping. [RDD2022](https://doi.org/10.6084/m9.figshare.21431547.v1) could not be downloaded in this run. These sources and the two unavailable historical GrievanceGrid archives were excluded from training.

## Reproduce locally

Use Python 3.12 and the installed backend environment. Run from the repository root. Keep the private data directory outside version control. The NYC sample is live and may change. Compare checksums against the audit before comparing counts. Training overwrites the local weights, so run it in a separate checkout.

```bash
set -eu
export PYTHONPATH=backend OPENBLAS_NUM_THREADS=1
python -m pip install -r ml/requirements-civic.txt
python -m app.ml.install
D=../private-civic
mkdir -p "$D"
cp backend/app/ml/weights/mobile.onnx "$D/"
git clone https://github.com/Vaibhav-code15/Bengaluru-Municipality-Issue-Analysis.git "$D/city"
git -C "$D/city" checkout 8170b64b86a2c230e5e8b46923c4db9973ff36e6
git clone https://github.com/ahs695/Indian-Road-Damage-Infrastructure-Dataset.git "$D/irdid"
git -C "$D/irdid" checkout 98b12608720a2903878176598a3c94cf4d5561b6
curl -fLsS https://data.mendeley.com/public-api/zip/zndzygc3p3/download/1 -o "$D/qr.zip"
curl -fLsS https://data.mendeley.com/public-api/zip/7zzcmv2wz7/download/1 -o "$D/man.zip"
curl -fLsS https://raw.githubusercontent.com/Vonter/bbmp-citizen-grievances/main/data/citizen-grievances.csv.gz -o "$D/bbmp.gz"
curl -fLsS 'https://data.cityofnewyork.us/resource/erm2-nwe9.csv?$limit=50000&$select=unique_key,complaint_type,descriptor,resolution_description,status' -o "$D/nyc.csv"
python ml/municipal_audit.py "$D"
python ml/train_civic.py text "$D"/city/data/*.csv
python ml/extract_features.py "$D"
python ml/train_civic.py vision "$D/features.npz"
```

## Verification

Local runs covered the Next production build, Expo Android export, both app type checks, scoped lint, API client tests, SQLite backend tests, an ONNX smoke test and Chromium. The browser suite covers scroll behaviour, the mobile resident to desktop officer workflow, keyboard dialog dismissal and enlarged text at 360, 390, 430, 768, 1024, 1440 and 1920 pixels. For a local browser run use a disposable database ending in `_test`, run Alembic and `python -m tests.seed_e2e` from backend, then start the API and web server and run Playwright in apps/web. The local runner used an alternate Chromium binary. GitHub Actions ran all 48 backend tests including the migrated PostGIS location check. Local runs passed 14 API client tests, 20 browser tests, workspace type checks, lint and the repository guard. The guard checks application source and skips dependency and generated directories. Physical devices and deployment remain unchecked.

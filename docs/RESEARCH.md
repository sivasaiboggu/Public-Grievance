# Street scenes and complaint outcomes

## When a road is visible

The previous EfficientNet experiment trained on 2,982 road positives out of 3,501 training images. It predicted road damage for every website example. A likely contributor was the strong association between street imagery and road labels. This experiment changes both features and sampling, so it cannot isolate a single cause.

We downloaded the other 4,598 India images with empty annotations from the [RDD2022 mirror](https://huggingface.co/datasets/dronefreak/RDD2022/tree/992911b855dc45b5be66a6efcd11b9a04f660ed0). Credit to Arya et al., [RDD2022](https://doi.org/10.6084/m9.figshare.21431547), CC BY-SA 4.0 per mirror. The [inventory](../ml/street_counts.json) flags 587 similar images against earlier scenes and accepted images using a 64-bit difference hash at distance six, including reflections. The other 4,011 are candidates for annotation. None were assumed defect-free or used as training labels.

On every sixteenth file in the original empty-label pool, the old model returned 288 road suggestions in 288 attempts. The replacement returned 107. This [stress test](../ml/scene_audit.json) includes potential near matches. These are suggestion counts, not estimates of error.

## Classifier comparison

We kept the original scene partitions for the 638 IRDID and 600 waste photos described in [Datasets](DATASETS.md). We excluded the road-only RDD training pool. Four logistic heads use frozen [quantized CLIP ViT-B/32](https://huggingface.co/Xenova/clip-vit-base-patch32/tree/6b7c523703ae26e39be4b03774966f8571c7f523) features and a fixed text direction for each category. We used 746 training images, 256 validation images for thresholds and 236 test images. The runtime uses independent scores and can suggest several categories or none. Scores are uncalibrated.

| Defect | Positives in test | Prior F1 | Precision | Recall | New F1 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Road | 75 | 88.89% | 97.18% | 92.00% | 94.52% |
| Waste | 119 | 98.72% | 100% | 99.16% | 99.58% |
| Standing water | 19 | 88.24% | 89.47% | 89.47% | 89.47% |
| Open drain or manhole | 11 | 80.00% | 100% | 81.82% | 90.00% |

The [zero-shot approach](../ml/semantic_photo.json) got four website examples right but performed poorly across the test set. The [trained model](../ml/clip_results.json) identified the road, waste and water scenes and abstained on the manhole. We inspected both the website and the test split during development. A fresh, independent phone-photo evaluation remains necessary. The backend replay matched every confusion matrix. The public demo keeps research suggestions disabled.

### Local review

Install the backend with its vision extra and the ML dependencies. Run from the repository root. The installer verifies hashes and leaves the runtime switches unchanged.

```sh
python -m pip install -e './backend[dev,vision,indic]' -r ml/requirements.txt
python ml/install_scene.py
```

Set `GG_RESEARCH_SCENE_ENABLED=true` for a development API with `GG_PHOTO_CHECK_ENABLED=true` and `GG_CITIZEN_PHOTO_HINT_ENABLED=false`. Run inline analysis for a local demo. The production configuration excludes this experiment. To reproduce the comparison first follow the [India preparation steps](DATASETS.md#reproduce-locally) through the EfficientNet export. Use a separate checkout to retrain. A newly fitted head with different bytes needs independent review and an updated checksum before installation.

```sh
python ml/street_pool.py
python ml/audit_streets.py
python ml/semantic_photo.py
python ml/clip_features.py
python ml/clip_train.py
python ml/check_scene.py
```

## What a complaint rating can tell us

The [BBMP Sahaaya 2.0 database](https://github.com/Vonter/bbmp-citizen-grievances/tree/d5f684c452af479ffdf577f6574873857041e0cc) is provided by Vonter from Bengaluru Smart City Limited and BBMP, under the [Open Database License](https://opendatacommons.org/licenses/odbl/1-0/). Preserve attribution and offer any publicly used adapted database under the same license. Run `python ml/sahaaya.py` for the pinned archive and aggregate experiment. Keep personal data private. No raw records or fitted staff-note weights are published.

Of 1,316,505 records, 42,415 had ratings. The audit excluded 972 missing or out-of-range years outside 2020–2026. We compared low (1–2) and high (4–5) ratings on closed or resolved reports with usable staff remarks. We retained the earliest occurrence of each normalized remark, removing 7,576 repetitions. The split uses 1,296 cases through 2024, 2,254 in 2025 and 1,389 in 2026. The [rating classifier](../ml/sahaaya.json) flagged 1,388 of 1,389 test cases. Precision was 30.19% against 30.24% prevalence. Do not deploy it. Ratings are sparse, staff remarks can be templated, and the data do not link verified image pairs.

## Training and verification

Use the [free GPU notebook](https://colab.research.google.com/github/sivasaiboggu/Public-Grievance/blob/main/ml/GrievanceGrid.ipynb) to run staged IndicBERTv2 fine-tuning. Select a free GPU and run the cells in order. Save the resulting archive privately. The CPU experiment uses `python ml/fetch.py --bengaluru --indic` followed by `python ml/indic_wards.py`. It trains new heads on frozen features, with a 32-token limit. The staged GPU path uses 96 tokens. The Bengaluru split has no verified language labels. A multilingual forward and backward check validates execution only.

For resolution training, provide licensed, de-identified before and after pictures under `datasets/resolution/` with a `pairs.csv` containing this header.

```csv
before,after,resolved,site_id,split,independent_review,same_site
```

Use relative image paths, an anonymized site key, a reviewed outcome of 0 or 1 and a split of train, validation or test. Both review and same-site fields must be yes. Require both outcomes in each fold. Keep all images from a site together. Run `python ml/resolution_pairs.py` to train a pair classifier on frozen image features. It stops on missing labels, repeated photos or overlapping sites. Run `python -m pytest -q ml/test_resolution_pairs.py` to check these safeguards. The project lacks independent pairs. No resolution model has been trained or activated. Officers retain responsibility for closure.

### Held-out ward results

The [CPU IndicBERTv2 experiment](../ml/indic_wards.json) used the [same complaint folds](DATASETS.md#complaint-text) as the [hashed word benchmark](../ml/ward_metrics.json). The encoder stayed frozen. We trained eight independent logistic heads on 7,934 complaints and chose thresholds on 3,914 validation records. The 3,227 test complaints came from different wards. Only drainage improved. The updated weights remain private. Full encoder fine-tuning and independent multilingual evaluation are outstanding.

| Category | Hashed word F1 | Frozen IndicBERTv2 F1 |
| --- | ---: | ---: |
| Road damage | 76.23% | 71.59% |
| Garbage | 85.75% | 83.05% |
| Waterlogging | 15.38% | 11.67% |
| Open drain | 24.00% | 17.78% |
| Street light | 80.30% | 76.57% |
| Water supply | 75.14% | 71.86% |
| Drainage | 34.44% | 42.42% |
| Damaged property | 42.50% | 28.32% |

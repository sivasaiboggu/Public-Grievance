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

### When the classifier abstains

In local officer review, the API can return a separate `review_category` when all the trained heads abstain. We compare the best text prompt group with its nearest competitor, including an unrelated scene. For each category we picked the smallest cosine gap from 0.02 to 0.10 in steps of 0.01 with at least five correct matches and zero incorrect matches on the 256 validation images. Road required 0.03 and the other three required 0.02. These thresholds can still produce errors on new images.

[Replay results](../ml/review_results.json) show one extra cue for the open manhole website example and none on the 236 internal test photos. The cue leaves scores, flags and the selected category unchanged. The three classifications and one inspection cue are a diagnostic, with no measured increase in test F1.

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
python ml/calibrate_review.py
python ml/replay_review.py
```

## Municipal works and pothole locations

Run `python ml/municipal_inventory.py` at the repository root to fetch pinned files, verify SHA-256 digests and regenerate the [aggregate results](../ml/municipal_inventory.json). Keep the downloaded archives private because they can contain contact information.

| Source | Rows read | Retained | Interpretation |
| --- | ---: | ---: | --- |
| [Vonter, Bengaluru municipal accounts](https://github.com/Vonter/blr-municipal-accounts/tree/14b88093d18b9ba10c60a7a72b0b1411d24e2c5d) | 96,165 | 90,140 | BBMP/GBA bills by work bill ID. Excluded 6,025 missing, invalid or out-of-window dates (1990–2026). |
| [Vonter, Bengaluru tenders](https://github.com/Vonter/blr-tenders-bids/tree/d405c52e842cfdd1b1b225eaca1112bf76d03a0c) | 134,218 | 134,218 | Karnataka procurement records by source and tender number. |
| [EDK Earth, global potholes](https://huggingface.co/datasets/EDK-Earth/global-potholes-dataset/tree/a196a6b77c9fa19ba4b045850bb427985ec89fbc) | 29,261 | 859 | Of 863 India rows, four repeated coordinates. Coverage varies by location. |

The accounts and tender databases are distributed under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). Preserve attribution and license notices and share publicly used adapted databases under the same terms. The India selection from EDK Earth is credited under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

English topic patterns matched 55,746 bills and 63,027 tenders. These overlapping counts help locate relevant descriptions for future review. A project can have several bills and tenders. There is no join to complaints or photos, and a pothole coordinate provides no visual label. None of these records trained the classifiers.

## What a complaint rating can tell us

The [BBMP Sahaaya 2.0 database](https://github.com/Vonter/bbmp-citizen-grievances/tree/d5f684c452af479ffdf577f6574873857041e0cc) is provided by Vonter from Bengaluru Smart City Limited and BBMP, under the [Open Database License](https://opendatacommons.org/licenses/odbl/1-0/). Preserve attribution and offer any publicly used adapted database under the same license. Run `python ml/sahaaya.py` for the pinned archive and aggregate experiment. Keep personal data private. No raw records or fitted staff-note weights are published.

Of 1,316,505 records, 42,415 had ratings. The audit excluded 972 missing or out-of-range years outside 2020–2026. We compared low (1–2) and high (4–5) ratings on closed or resolved reports with usable staff remarks. We retained the earliest occurrence of each normalized remark, removing 7,576 repetitions. The split uses 1,296 cases through 2024, 2,254 in 2025 and 1,389 in 2026. The [rating classifier](../ml/sahaaya.json) flagged 1,388 of 1,389 test cases. Precision was 30.19% against 30.24% prevalence. Do not deploy it. Ratings are sparse, staff remarks can be templated, and the data do not link verified image pairs.

## Training and verification

Use the [free GPU notebook](https://colab.research.google.com/github/sivasaiboggu/Public-Grievance/blob/main/ml/GrievanceGrid.ipynb) to run staged IndicBERTv2 fine-tuning. Select a free GPU and run the cells in order. Save the resulting archive privately. The CPU experiment uses `python ml/fetch.py --bengaluru --indic` followed by `python ml/indic_wards.py`. It trains new heads on frozen features, with a 32-token limit. The staged GPU path uses 96 tokens. The Bengaluru split has no verified language labels. A multilingual forward and backward check validates execution only.

For resolution training, provide licensed, de-identified before and after pictures under `datasets/resolution/` with a `pairs.csv` containing this header.

```csv
before,after,resolved,site_id,split,independent_review,same_site
```

Use relative image paths, an anonymized site key, a reviewed outcome of 0 or 1 and a split of train, validation or test. Both review and same-site fields must be yes. Require both outcomes in each fold. Keep all images from a site together. Run `python ml/resolution_pairs.py` for the linear baseline or `python ml/resolution_pairs.py --cross` for the notebook model. The latter pools each frozen EfficientNet feature map into a 4 × 4 grid and jointly processes all 32 ordered patches with self-attention. It selects a checkpoint by validation loss and a decision threshold by validation F1. Save the resulting `checkpoints/resolution_cross` privately before disconnecting. It stops on missing labels, repeated photos or overlapping sites. Run `python -m pytest -q ml/test_resolution_pairs.py` to check these safeguards. The project lacks independent pairs. No resolution model has been trained or activated. Officers retain responsibility for closure.

### Held-out ward results

The [CPU IndicBERTv2 experiment](../ml/indic_wards.json) used the [same complaint folds](DATASETS.md#complaint-text) as the [hashed word benchmark](../ml/ward_metrics.json). The encoder stayed frozen. We trained eight independent logistic heads on 7,934 complaints and chose thresholds on 3,914 validation records. The 3,227 test complaints came from different wards. Only drainage improved over the word model with a frozen encoder.

We then ran [staged fine-tuning](https://github.com/sivasaiboggu/Public-Grievance/blob/dff7eba24c0b4e6aa7d6a39b60884f52aaf62b22/ml/compare.py) on a free Colab Tesla T4. The notebook trained the head, unfroze the last block and then the whole encoder, keeping the best validation loss across stages. [Test results and ONNX checksum](../ml/indic_colab.json) are transcribed from the successful export. The two-example PyTorch and ONNX parity check passed. The split and class mapping stay fixed, while token length, training method and threshold search differ between experiments.

Macro F1 rose from 50.41% for the frozen encoder to 59.23%. Waterlogging had 47 test positives and open drains had 17. Only 10 of 54 open drain predictions were correct. Keep the model offline pending independent phone, language and multi-issue evaluation. The repository contains no complaint text or fine-tuned encoder weights from the run.

| Category | Hashed word F1 | Frozen IndicBERTv2 F1 | Fine-tuned F1 |
| --- | ---: | ---: | ---: |
| Road damage | 76.23% | 71.59% | 76.34% |
| Garbage | 85.75% | 83.05% | 87.18% |
| Waterlogging | 15.38% | 11.67% | 23.42% |
| Open drain | 24.00% | 17.78% | 28.17% |
| Street light | 80.30% | 76.57% | 82.37% |
| Water supply | 75.14% | 71.86% | 80.85% |
| Drainage | 34.44% | 42.42% | 51.34% |
| Damaged property | 42.50% | 28.32% | 44.16% |

### Recovering a training run

The notebook streams training logs and saves the best validation checkpoint at each improvement. If export fails, keep the same datasets, code and runtime, then run `python ml/compare.py indic --evaluate-only` with `checkpoints/indic/best.pt` in place. Archive completed outputs before retraining. An evaluation file alone contains scores only. The exporter writes `metrics.json` after the ONNX logits agree with PyTorch on a two-example batch.

For local analysis install the backend semantic extra and point the reader at the extracted model folder. Use only a trusted export. The reader checks the class order and model hash, runs the 96-token model on CPU and applies per-category thresholds. It is separate from the public API.

```python
from pathlib import Path
from app.ml.indic_export import ResearchEncoder

model = ResearchEncoder(Path("checkpoints/indic"))
print(model.predict(["The street lamp outside the school is broken."]))
```

## January comparison

The [agency experiment](../ml/service_benchmark.json) classified 3,095 eligible test reports and excluded 132. Accuracy was 91.11% against a majority baseline of 82.07%. Macro F1 was 65.14%. BCP recall was zero. Audit agency names in descriptions and obtain independent local labels before recommending any department.

Demand fitting used 1,219,536 historical reports and Monday-aligned week buckets. Mean absolute error was 676.49 reports against 766.91 for the four-week mean and 777.16 for persistence. The dashboard uses four rolling seven-day blocks ending yesterday in India. This transfer to other weekdays and cities remains unvalidated. Sparse histories suppress estimates.

The private scene candidate scored 94.52%, 99.58%, 92.31% and 90.00% F1 for roads, garbage, waterlogging and open drains. Only 19 and 11 positives underpin the last two values. These are internal diagnostics. See [model cards](RELEASE.md).

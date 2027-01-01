> See [street scenes and complaint outcomes](RESEARCH.md) for the follow-up experiments.

# Training data and release criteria

Results below belong to the India research run. Raw files, unredacted complaints and locations stay out of Git. The [older four-source experiment](MODEL_CARD.md) and the [earlier text evaluation](INDIA_DATA.md) are separate baselines.

## Photographs

| Source | Terms and use | Limits |
| --- | --- | --- |
| [RDD2022 original](https://doi.org/10.6084/m9.figshare.21431547) and [four-class mirror](https://huggingface.co/datasets/dronefreak/RDD2022/tree/992911b855dc45b5be66a6efcd11b9a04f660ed0) | The mirror specifies CC BY-SA 4.0. Arya et al., RDD2022. From 7,706 India files, verified the 3,108 nonempty YOLO annotations and downloaded the associated photos. Longitudinal, transverse and alligator cracks and potholes map to road damage. Removed 353 perceptual matches, including mirrors. All 2,755 retained images went to training. | Vehicle perspectives. Empty annotations were excluded. Original country splits were rearranged by the mirror. Retain attribution and share-alike terms for adapted data. |
| [Indian Road Damage and Infrastructure Dataset](https://github.com/ahs695/Indian-Road-Damage-Infrastructure-Dataset/tree/98b12608720a2903878176598a3c94cf4d5561b6) | CC BY 4.0. Restored 638 files by SHA-256. Road defects 385, waterlogging 95, open manholes 56, construction backgrounds 102. | Small positive counts. Scene groups reduce the risk of leakage but do not identify every location. |
| [Garbage Classification 3](https://huggingface.co/datasets/keremberke/garbage-object-detection) | CC BY 4.0. Restored 600 annotated images by SHA-256. Material objects count as waste. | An object in view does not establish illegal dumping. The sample is not exclusively Indian. |
| [Pune QR4Change](https://doi.org/10.17632/zndzygc3p3.2) and [pothole segmentation](https://huggingface.co/datasets/keremberke/pothole-segmentation) | CC BY 4.0. Retained the historical manifest of 4,644 Pune and 89 supplementary road images. The Pune archive returned 403. These 4,733 images were excluded from the refreshed run. | Do not add the old and new totals together. |
| [TACO](https://github.com/pedropro/TACO) | Reviewed 1,500 image records with 4,784 annotations. The license field is missing on 715 images, generic CC on 319 and an OpenLitterMap database notice on 466. Excluded pending photo-specific rights. | Litter objects are weak proxies for municipal dumps. |

### Internal evaluation

[3,993 images](../ml/india_audit.json) include 3,501 training, 256 validation and 236 test images. The historical scene folds were preserved for the 1,238 restored images. The RDD pool was compared to those images and earlier accepted RDD samples with a 64-bit difference hash, including flips, at Hamming distance six. Only RDD is isolated to one split. IRDID and waste examples still span splits. This is not a geographic or source-independent test. Unlabelled co-occurring defects may be counted as negatives.

| Class | Positives | Shortfall to 2,000 | Test positives | Precision | Recall | F1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Road | 3,140 | 0 | 75 | 92.75% | 85.33% | 88.89% |
| Waste | 600 | 1,400 | 119 | 100% | 97.48% | 98.72% |
| Waterlogging | 95 | 1,905 | 19 | 100% | 78.95% | 88.24% |
| Open manhole | 56 | 1,944 | 11 | 88.89% | 72.73% | 80.00% |

Street lighting, water supply, drainage and public property each lack 2,000 labelled photo positives. The frozen ImageNet EfficientNet-B0 feeds four independent class-balanced logistic heads. Validation selected the F1 thresholds. [Confusion matrices](../ml/india_metrics.json) use rows for actual negative and positive and columns for predicted negative and positive. The [ONNX replay](../ml/india_replay.json) matched all 236 cases. Maximum absolute PyTorch/ONNX difference was 0.00000042 on three parity inputs. All four existing website probes were classified as road damage, including the waste, waterlogging and manhole scenes. Class balance and source differences need investigation.

## Complaint text

[BBMP complaint mirror](https://github.com/sharmila-udaiyar/bengaluru-civic-complaints-analytics/tree/299d9eae0b971c62eade7059b1985cc6c7327369) contains 16,038 Bengaluru records. The repository declares MIT. Rights to redistribute individual complaints are unconfirmed. Do not publish the raw file or use it for public inference. Only aggregate metrics are included. The historical sample covers 2019–2022, with local vocabulary and category noise. The [mapping and cleaning code](../ml/ward_benchmark.py) removes flagged duplicates, short and conflicting records and cross-split prefix matches. Numeric strings, URLs and emails are stripped. Other identifiers can remain.

Whole wards are assigned deterministically. The [hashed unigram and bigram benchmark](../ml/ward_metrics.json) has 7,934 training, 3,914 validation and 3,227 test records. The 15,075 retained examples include 5,331 other complaints. Validation picked thresholds for independently trained SGD logistic heads. No language labels were inferred.

| Category | Positives | Shortfall to 1,000 | Precision | Recall | F1 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Road damage | 3,697 | 0 | 70.86% | 82.47% | 76.23% |
| Waste | 3,678 | 0 | 85.70% | 85.80% | 85.75% |
| Street lighting | 1,210 | 0 | 84.71% | 76.33% | 80.30% |
| Water supply | 306 | 694 | 70.83% | 80.00% | 75.14% |
| Waterlogging | 221 | 779 | 15.91% | 14.89% | 15.38% |
| Manhole and open drain | 88 | 912 | 18.18% | 35.29% | 24.00% |
| Drainage | 390 | 610 | 41.27% | 29.55% | 34.44% |
| Public property (broken footpath proxy) | 154 | 846 | 40.48% | 44.74% | 42.50% |

## Other sources screened

No rows were imported from these candidates. [Roboflow manholes](https://universe.roboflow.com/qassim-university-rgdar/open-manhole-image-dataset1), [Mendeley road objects](https://data.mendeley.com/datasets/7zzcmv2wz7/1), [Hugging Face text](https://huggingface.co/datasets/DataCreatorAI/data-1753977135923), [Kaggle street light fault prediction](https://www.kaggle.com/code/vizeno/street-light-fault-prediction), [Zenodo streetlights](https://zenodo.org/records/6046759) and [data.gov.in](https://www.data.gov.in/) need verified source rights, task-specific labels and geographic suitability. Counts and licenses for these candidates remain unverified. A visible manhole cover or streetlight alone is insufficient evidence of a defect.

## Reproduce locally

Use an isolated environment with the backend installed. Run from the root. The photo commands write raw and derived files to ignored directories. The text download includes personal information. Restrict local access and remove it after analysis.

```sh
python -m pip install -r ml/requirements.txt
python ml/fetch_india.py
python ml/collect_india.py
python ml/india_images.py
python ml/transfer.py
python ml/export_india.py
python ml/check_india.py
python ml/fetch.py --bengaluru
python ml/ward_benchmark.py
```

The export can also run alone with the committed heads. See [version and checksums](../ml/india-b0.json). CPU training was executed. GPU comparison, quantization assessment, independent field testing, per-language metrics and trained resolution verification are NOT RUN. [Colab notebook](../ml/GrievanceGrid.ipynb) or `bash ml/run_comparison.sh` runs the proposed GPU comparison. It uses staged unfreezing, class weights, early stopping and training-only augmentations. The current labels are single issue, even though the loss allows multiple positives. Do not promote model suggestions without at least 85% precision and 80% recall for each enabled category and language on independent real phone or complaint data. Keep the field set outside model selection. Require verified same-site before/after pairs and independently reviewed outcomes for a resolution model.

## Municipal accounting coverage

[Aggregate audit](../ml/accounts.json) of three Bengaluru IFMS archives from [Vonter](https://github.com/Vonter/blr-municipal-accounts) covers 1,919,122 receipts, 91,760 payments and 383,407 DC bills. One bill date failed validation. The 2,394,289 raw rows add zero complaint labels and zero verified repairs. The audit script pins checksums. Keep raw financial records private.

Run `python ml/india_images.py --shared-scenes` after fetching the historical sources. It requires exactly 1,238 restored scenes and excludes the extra road-only training examples. Preserve the original splits. No additional field set was accepted in this release.

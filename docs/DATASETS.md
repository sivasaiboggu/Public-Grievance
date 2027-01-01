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

## January 2027 waste-object comparison

[Reproduction run](https://github.com/sivasaiboggu/Public-Grievance/actions/runs/53113317373) · [metrics](../ml/waste-results.json) · [script](../ml/waste_objects.py)

Garbage Classification 3 by keremberke (CC BY 4.0, linked above). Both pinned valid and test archives yielded 3,140 annotated files. We excluded 600 exact matches and 179 perceptual matches including reflections against the shared scenes and accepted additions. All 2,361 remaining images joined the training partition. This subsumes the earlier single-archive candidate search. Do not add those counts together.

We measured visible waste objects only. We used frozen EfficientNet-B0 features and fitted a balanced logistic classifier twice. The 746 original training scenes became 3,107. The 256 validation and 236 test scenes were unchanged. F1 increased from 98.29% to 100% on this internal test with 119 positives. The threshold was chosen separately on validation for each fit. Waste positives and negatives are from different collections, so source recognition may explain even perfect scores. The source archives were repurposed for a custom split and this is not a benchmark against the source publisher's test set. No model from this run is served. A municipal dumping model needs scene-level labels and independent field tests.

Run `python ml/waste_objects.py` from the root after installing ml/requirements.txt in a clean research checkout. It rebuilds the local India manifest and rewrites ml/india_audit.json for the shared subset. Keep the original audit separate.

Additional sources for review include [Waterlogging v2](https://universe.roboflow.com/yolo-and-car-accident-detection-xaltb/waterlogging/dataset/2) and [Open-Manholes](https://universe.roboflow.com/aibased-solution-for-realtime-detection-of-road-anomalies-d6eay/open-manholes). Check original photo provenance, class labels, and overlap before use. Neither is counted above.

## Expanded photo experiment · January 2027

We tested whether adding more pictures improves recognition of road damage, visible waste, waterlogging and open drains. Neither experiment changes live category suggestions. The live form uses multilingual text rules and local photo-quality checks. A photo of a bottle is evidence of an object, not proof of a dumping complaint.

### What was used

| Source | Retained in this comparison | What it shows |
| --- | ---: | --- |
| [IRDID](https://github.com/ahs695/Indian-Road-Damage-Infrastructure-Dataset/tree/98b12608720a2903878176598a3c94cf4d5561b6) | 638 | 385 road defects, 95 waterlogged roads, 56 open manholes and 102 construction scenes |
| [Garbage Classification 3](https://huggingface.co/datasets/keremberke/garbage-object-detection/tree/d8ad1490da2686d7af5c6a7f3d8844f0f9542b0f) | 4,959 | 600 existing scenes, 2,359 retained from reprocessing and 2,000 additional object photos |
| [Pothole segmentation](https://huggingface.co/datasets/keremberke/pothole-segmentation) | 89 | Annotated road defects restored from a historical source |

The three collections are credited above under CC BY 4.0. Images were resized and the COCO labels were collapsed to object presence. No raw images are in Git. The three supplementary archives for potholes were verified against repository SHA-256 checksums. We recorded the waste train archive revision and SHA-256 in the metrics and pinned both for the second run.

**5,686 unique retained entries in this run** include 5,194 training, 256 validation and 236 test images. The 2,089 training additions combine 2,000 newly sampled waste photos with 89 historical pothole photos. The earlier waste experiment sorted by file name. Here we sorted by the hash of the file name, changing which near matches survived. Of 3,140 records, 600 matched exactly and 181 were excluded by the perceptual test. The new waste sample scanned 2,093 annotated files and excluded 93 similar images before reaching 2,000. Comparisons used difference hashes and mirrored images with a Hamming radius of six. This cannot rule out all shared scenes. Historical RDD, Pune and earlier experiment totals must not be added to this count.

### How to read the results

The [initial run](https://github.com/sivasaiboggu/Public-Grievance/actions/runs/53114277155) compared 3,105 and 5,194 training images. Both used frozen EfficientNet-B0 features and four logistic classifiers. In the [follow-up](https://github.com/sivasaiboggu/Public-Grievance/actions/runs/53114678347), we averaged features from each image and its reflection, then compared ordinary class balancing with additional weighting to reduce the influence of dominant categories. Both follow-up variants used 5,194 images. Thresholds were chosen on validation data.

| Internal F1 | Test positives | Baseline | Expanded | Expanded + reflection | Reflection + weighting |
| --- | ---: | ---: | ---: | ---: | ---: |
| Road damage | 75 | 91.55% | 88.41% | 87.77% | 94.59% |
| Visible waste | 119 | 100.00% | 99.58% | 100.00% | 100.00% |
| Waterlogging | 19 | 88.24% | 83.33% | 88.24% | 88.24% |
| Open drain / manhole | 11 | 84.62% | 80.00% | 83.33% | 90.00% |

[Detailed metrics](../ml/scene-comparison.json) · [Training code](../ml/expand_scenes.py)

More examples alone reduced all four F1 scores. The second run improved roads and open drains over the baseline. Waterlogging and waste finished level with baseline. The weighted model missed 2 of 11 open drains and 4 of 19 waterlogging positives. The same 236 test photos have been inspected across experiments. The waste images come from a different source than other classes. Generalization to new cities, camera types and real complaints remains unmeasured. We kept the weights as research artifacts only.

For reproduction, run the Balanced scene training workflow manually or run `python ml/expand_scenes.py` in a fresh checkout with the dependencies from that workflow. It rebuilds the shared folds, overwrites the working copy of ml/india_audit.json and exports local heads and aggregate metrics. With each class in scene-weights.npz the last two entries are intercept and threshold. The preceding 1,280 coefficients expect mirror-averaged EfficientNet-B0 features.

### Text and assistance

The earlier Bengaluru topic benchmark retained 15,075 of 16,038 descriptions. The separate BBMP Sahaaya study covered 1,316,505 records for outcome and demand research. Neither is input to Grid Guide. Grid Guide uses local TF-IDF retrieval over written guidance and multilingual FAQs. The application never sends chat messages to a model provider. Photo warnings are local image measurements, not the research classifier.

## Expanded photo experiment with Indian road scenes

The [10,440-image run](../ml/extended-results.json) used 9,948 training images, 256 validation images and the same 236 test images as the 5,686-image comparison. The 3,993-image India research inventory includes 2,755 Indian RDD road images in training. We added 2,358 annotated waste images from the archived validation and test sources, 89 pothole images and 4,000 waste images from the pinned training archive. All additions entered training only. The waste data covers multiple locations and depicts objects, so a positive label cannot establish a dumping incident.

We averaged frozen EfficientNet-B0 features for each original image and its horizontal reflection, then trained four weighted logistic classifiers on CPU. Validation F1 determined each threshold. Reusing this historical test set across experiments limits the strength of the comparison.

| Category | Previous weighted F1 | Expanded weighted F1 | Test positives |
| --- | ---: | ---: | ---: |
| Road damage | 94.59% | 87.32% | 75 |
| Visible waste | 100.00% | 99.17% | 119 |
| Waterlogging | 88.24% | 88.24% | 19 |
| Open drain or manhole | 90.00% | 83.33% | 11 |

**Release decision** · Keep these [weights](../ml/extended-heads.npz) offline. On the [four project examples](../ml/extended-replay.json), the model flagged road damage in every scene. Only the road example triggered its expected category. These illustrations are a diagnostic check. Measuring field accuracy requires independent municipal photos with reviewed labels, especially wet roads, intact drain covers and waste in street scenes. Training had only 57 waterlogging and 34 open-drain positives.

### Reproduce the experiment

Follow the India setup above through `python ml/india_images.py` with the full inventory. Keep the verified EfficientNet-B0 checkpoint at `datasets/efficientnet.pth`. Run these commands from the repository root. The first regenerates the research heads and metrics. The second can also run separately with the committed heads and the backbone.

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=2 python ml/expand_scenes.py --large
python ml/check_extended.py
```

Each head contains 1,280 coefficients, its intercept and its decision threshold. Source credits and terms appear in the photographs table above. No raw photographs are included in this update.

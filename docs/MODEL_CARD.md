> Historical baseline. See the [India research run](DATASETS.md) for the latest results and release limits.

# GrievanceGrid model and data notes

## What this run covers

Version `gg-pune-2` replaces the earlier 1,327-image experiment. The original training report in `ml_assets` describes a separate historical experiment. This run uses a frozen ImageNet EfficientNet-B0 with four independently fitted logistic heads. It does not depend on the earlier private checkpoints. The exported graph shares the feature extractor and returns four sigmoid probabilities in the order defined in [train_images.py](../ml/train_images.py).

### Sources and changes

| Source | Use |
| --- | --- |
| [QR4Change, version 2](https://doi.org/10.17632/zndzygc3p3.2) by Yash Maske, Shubhankar Jakate, Chandrakant Thakare and Sakshi Lokhande | 4,938 files from public sources and Pune fieldwork. The archive has 1,004 pothole positives, 1,962 road negatives, 713 waste positives and 1,259 waste negatives. The published summary lists one fewer waste positive. |
| [Indian Road Damage & Infrastructure Dataset contributors, revision 98b1260](https://github.com/ahs695/Indian-Road-Damage-Infrastructure-Dataset/tree/98b12608720a2903878176598a3c94cf4d5561b6) | Potholes, cracks and broken edges map to road damage. Waterlogged roads and open manholes supply two more labels. Construction sites are background examples. |
| [Material Identification, Garbage Classification 3, via keremberke](https://huggingface.co/datasets/keremberke/garbage-object-detection) | Up to 300 annotated examples per validation and test archive, selected by a hash of the filename. Any annotated material counts as waste. |
| [Pothole segmentation via keremberke](https://huggingface.co/datasets/keremberke/pothole-segmentation) | Annotated positives across three archives supplement road damage. |
| [Multilingual MiniLM](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2) | Pretrained quantized model with attention-mask mean pooling and L2 normalization. No local fine-tuning. |

The four photo sources identify [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) terms. The manifest attributes each file to a source path. We changed labels, selected subsets, grouped images and created new splits. Images are resized to 224 × 224 RGB and normalized with ImageNet mean and standard deviation. Raw photos are not redistributed here. The separate cover-presence dataset was excluded because a visible cover is not a defect label.

The [image audit](../ml/audit.json) counted 6,632 candidates. SHA-256 identified 610 repeats. We excluded five unreadable files and 46 unique files with conflicting labels. The 5,971 retained files form 5,634 groups using connected components of 64-bit difference hashes, including horizontal flips, with a distance cutoff of six bits. This reduces leakage but cannot guarantee that two different views of one location stay together.

| Split | Road | Waste | Water | Manhole | Background | Total |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Train | 849 | 784 | 57 | 34 | 1,859 | 3,583 |
| Validation | 283 | 261 | 19 | 11 | 620 | 1,194 |
| Test | 283 | 261 | 19 | 11 | 620 | 1,194 |

Stratified group folds use seed 42. Class-balanced logistic regression uses C = 0.1. Validation selects each threshold by F1, breaking ties toward the higher threshold. Confusion matrices are ordered as true negatives, false positives, false negatives and true positives by row. Per-image source labels can miss co-occurring defects. A negative example for one defect is treated as background and may contain another defect. Pune examples are mixed with other sources, so the full set cannot be described as municipal uploads or as entirely Indian. No source-independent municipal evaluation has been performed. Do not compare these results with an official benchmark split.

## Reproduce from the repository root

Use the Python environment from the README. Raw inputs stay under ignored directories. Download checksums and the pinned source commit are in [fetch.py](../ml/fetch.py).

```sh
python ml/fetch.py --datasets
python ml/prepare.py datasets
python ml/train_images.py --train datasets
python ml/verify.py datasets
python ml/field_check.py  # optional, requires pdftoppm from Poppler
```

Training replaces the manifest, saved heads and metrics. Run in a clean working tree to inspect changes. To export the checked-in heads alone, omit `--train datasets`. The exporter compares PyTorch and ONNX output before installing the graph. The legacy four-checkpoint exporter now fails on absent or incompatible weights.

## External checks and limits

The [field check](../ml/field_results.json) uses the website's [four credited photographs](../apps/web/public/images/auth/credits.json) and five cleanup pairs from a government report. We did not use these probes to select thresholds.

| Website photo | Categories over threshold |
| --- | --- |
| Road damage | None |
| Waste | None |
| Waterlogging | None |
| Manhole cover | Road damage |

None triggered its intended category. The cover is not a confirmed open hole. These images are too few for a reliable estimate, but they show why the app keeps resident photo hints off by default.

The garbage score fell in three of the five cleanup pairs. It went from above to below the 0.60 threshold in only two. Two pairs moved in the opposite direction. Changes in viewpoint, captions and the presence of people can all affect the score. This check cannot estimate the false closure rate. There is no trained resolution cross-encoder.

See [Indian complaint data and field evidence](INDIA_DATA.md) for the text classifiers, the original cleanup report, evaluation design and remaining gaps.

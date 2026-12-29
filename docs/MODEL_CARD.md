# GrievanceGrid model and data notes

## What this run covers

The original training report in `ml_assets` describes a separate historical experiment. This run uses a frozen ImageNet EfficientNet-B0 with four independently fitted logistic heads. It does not depend on the earlier private checkpoints. The exported graph shares the feature extractor and returns four sigmoid probabilities in the order defined in [train_images.py](../ml/train_images.py).

### Sources and changes

| Source | Use |
| --- | --- |
| [Indian Road Damage & Infrastructure Dataset contributors, revision 98b1260](https://github.com/ahs695/Indian-Road-Damage-Infrastructure-Dataset/tree/98b12608720a2903878176598a3c94cf4d5561b6) | Potholes, cracks and broken edges map to road damage. Waterlogged roads and open manholes supply two more labels. Construction sites are background examples. |
| [Material Identification, Garbage Classification 3, via keremberke](https://huggingface.co/datasets/keremberke/garbage-object-detection) | Up to 300 annotated examples per validation and test archive, selected by a hash of the filename. Any annotated material counts as waste. |
| [Pothole segmentation via keremberke](https://huggingface.co/datasets/keremberke/pothole-segmentation) | Annotated positives across three archives supplement road damage. |
| [Multilingual MiniLM](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2) | Pretrained quantized model with attention-mask mean pooling and L2 normalization. No local fine-tuning. |

The three photo sources identify [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) terms. The manifest attributes each file to a source path. We changed labels, selected subsets, grouped images and created new splits. Images are resized to 224 × 224 RGB and normalized with ImageNet mean and standard deviation. Raw photos are not redistributed here. The separate cover-presence dataset was excluded because a visible cover is not a defect label.

The image audit counted 1,694 candidates. SHA-256 removed 366 repeated files. One remaining image had conflicting labels and was excluded. The 1,327 retained files form 1,156 groups using connected components of 64-bit difference hashes, including horizontal flips, with a distance cutoff of six bits. This reduces leakage but cannot guarantee that two different views of one location stay together.

| Split | Road | Waste | Water | Manhole | Background | Total |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Train | 285 | 360 | 57 | 33 | 61 | 796 |
| Validation | 95 | 120 | 19 | 11 | 20 | 265 |
| Test | 94 | 120 | 19 | 12 | 21 | 266 |

Stratified group folds use seed 42. Class-balanced logistic regression uses C = 0.1. Validation selects each threshold by F1, breaking ties toward the higher threshold. Confusion matrices are ordered as true negatives, false positives, false negatives and true positives by row. Per-image source labels can miss co-occurring defects. No source-independent municipal evaluation has been performed. Do not compare these results with an official benchmark split.

## Reproduce from the repository root

Use the Python environment from the README. Raw inputs stay under ignored directories. Download checksums and the pinned source commit are in [fetch.py](../ml/fetch.py).

```sh
python ml/fetch.py --datasets
python ml/prepare.py datasets
python ml/train_images.py --train datasets
python ml/verify.py datasets
python ml/train_topics.py
```

Training replaces the manifest, saved heads and metrics. Run in a clean working tree to inspect changes. To export the checked-in heads alone, omit `--train datasets`. The exporter compares PyTorch and ONNX output before installing the graph. The legacy four-checkpoint exporter now fails on absent or incompatible weights.

## Text and field evidence

The English text baseline fits 40 fictional examples from the demo seed, ten per category. Five-fold stratified evaluation of the classifier alone gave 28 correct classifications out of 40. The interface adds high-specificity keywords, clause splitting and abstention. That combined feature has no validated multi-label accuracy. It does not extract issue spans or train IndicBERT.

The local multilingual smoke check used an English pothole report near a station. Cosine similarity was 0.699 with an English road-damage paraphrase, 0.912 with a Hindi pothole description and 0.048 with a waste complaint. These three checks verify execution only.

Field photos are compared by phase and visual hash. Reusing the same file across phases is blocked. A changed viewpoint, lighting or framing can change a hash without a repair. The officer makes the decision. There is no labelled before-and-after corpus or trained resolution cross-encoder in this run.

## Separate check on the four existing project photos

These [credited photographs](../apps/web/public/images/auth/credits.json) were not added to training or used to choose thresholds. Here are the actual outputs on the original JPEGs.

| Repository label | Categories over threshold |
| --- | --- |
| Road damage | Road damage |
| Garbage | Road damage, open manhole |
| Waterlogging | Road damage, open manhole |
| Manhole | Waste |

The final image shows a cover and has no verified open-manhole annotation. This small check exposes a domain gap. The waste training source includes isolated materials, while the example shows street demolition debris. An illustrated demo card also triggered waste with a 0.9955 score. The application excludes generated demo cards from photo rechecks, disables citizen photo hints by default and never uses model output as a confirmed hazard. The next evaluation needs independent street photos with multiple labels, intact covers, clear roads, construction debris and other difficult negatives.

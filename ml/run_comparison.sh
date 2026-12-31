#!/usr/bin/env bash
# Run from the repository root in an isolated CUDA environment.
set -euo pipefail
python -c 'import torch,sys; sys.exit(0 if torch.cuda.is_available() else "NOT RUN. Select a CUDA GPU runtime first.")'
python -m pip install -q 'transformers>=4.48,<5' 'timm>=1,<2' 'scikit-learn>=1.5,<2' 'onnx>=1.17' 'onnxruntime>=1.20' sentencepiece requests
export TOKENIZERS_PARALLELISM=false
python ml/fetch.py --bengaluru
python ml/ward_benchmark.py
for name in indic muril; do python ml/compare.py "$name"; done
python ml/collect_india.py
python ml/fetch_india.py
python ml/india_images.py
for name in efficientnet convnext vit; do python ml/compare.py "$name"; done

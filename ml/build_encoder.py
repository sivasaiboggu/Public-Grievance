"""Build a pinned EfficientNet-B0 feature encoder without arbitrary model code."""
import hashlib
from pathlib import Path
import time
import urllib.request

import onnx

URL = ("https://huggingface.co/onnxmodelzoo/efficientnet_b0_Opset17/resolve/"
       "e85fe4e72d83bebd0dacee53869c8822a5093aec/efficientnet_b0_Opset17.onnx")
SHA = "e76596a2b9e27c7c734c38550859105b43fec926f13447a84dad175eb994068a"


def build(target):
    for attempt in range(3):
        try:
            with urllib.request.urlopen(URL, timeout=90) as response:
                raw = response.read(22000000)
            break
        except OSError:
            if attempt == 2:
                raise
            time.sleep(3)
    if hashlib.sha256(raw).hexdigest() != SHA:
        raise ValueError("Unexpected encoder checksum")
    model = onnx.load_from_string(raw)
    graph = model.graph
    assert graph.node[-1].op_type == "Gemm"
    output = graph.node[-1].input[0]
    del graph.node[-1]
    del graph.output[:]
    graph.output.append(onnx.helper.make_tensor_value_info(output, onnx.TensorProto.FLOAT, [1,1280]))
    for item in list(graph.initializer):
        if item.name.startswith("classifier."):
            graph.initializer.remove(item)
    onnx.checker.check_model(model)
    onnx.save(model, target)


if __name__ == "__main__":
    build(Path("civic-encoder.onnx"))

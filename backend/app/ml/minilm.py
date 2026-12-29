"""Offline mean pooling for the multilingual MiniLM ONNX encoder."""

import numpy as np


class MiniLM:
    def __init__(self, directory):
        import onnxruntime as ort

        ort.disable_telemetry_events()
        from tokenizers import Tokenizer

        self.tokenizer = Tokenizer.from_file(str(directory / "tokenizer.json"))
        if hasattr(self.tokenizer, "enable_truncation"):
            self.tokenizer.enable_truncation(max_length=128)
        else:
            from tokenizers import Truncation

            self.tokenizer.truncation = Truncation(max_length=128)
            self.tokenizer = self.tokenizer.compile()
        options = ort.SessionOptions()
        options.intra_op_num_threads = 2
        self.session = ort.InferenceSession(
            str(directory / "model_quint8_avx2.onnx"), options, providers=["CPUExecutionProvider"]
        )

    def encode(self, text, normalize_embeddings=True):
        tokens = self.tokenizer.encode(text)
        fields = {
            "input_ids": tokens.ids,
            "attention_mask": tokens.attention_mask,
            "token_type_ids": tokens.type_ids,
        }
        inputs = {
            i.name: np.array([fields[i.name]], dtype=np.int64) for i in self.session.get_inputs()
        }
        hidden = self.session.run(None, inputs)[0][0]
        vector = np.average(hidden, axis=0, weights=tokens.attention_mask)
        if vector.shape != (384,) or not np.isfinite(vector).all():
            raise ValueError("Invalid MiniLM embedding")
        return vector / max(np.linalg.norm(vector), 1e-12) if normalize_embeddings else vector

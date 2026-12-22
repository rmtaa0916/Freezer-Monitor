"""Offline two-digit inference. No reading here is validated for alarms."""
from pathlib import Path
import hashlib
import itertools

import cv2
import numpy as np

MODELS = {
    "crnn": "f8f82555c9b5641e748af21f30dd1578fa3746bd7beb22a7467cb0d5c27ec9e0",
    "svtr": "8a9af9bd65f4a8e8357e56a9ac0a7bd794ee41c1d6b15f9a7086baa9c179c48d",
}


def load_sessions():
    import onnxruntime as ort
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = opts.inter_op_num_threads = 1
    sessions = []
    for name, digest in MODELS.items():
        data = (Path(__file__).parent / "segment_models" / (name + ".onnx")).read_bytes()
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError("MODEL_HASH")
        sessions.append(ort.InferenceSession(data, opts, providers=["CPUExecutionProvider"]))
    return sessions


def decode(logits):
    z = logits.squeeze()
    if z.ndim != 2 or z.shape[1] not in (15, 16) or not np.isfinite(z).all():
        return None
    path = [i for i, _ in itertools.groupby(z.argmax(-1)) if i]
    if len(path) != 2 or any(i > 10 for i in path):
        return None
    return "".join(str(i - 1) for i in path)


def infer(session, gray):
    spec = session.get_inputs()[0]
    h, w = spec.shape[-2:]
    w = w if isinstance(w, int) else 256
    k = min(w, int(gray.shape[1] * h / gray.shape[0]))
    batch = np.zeros((1, 1, h, w), np.float32)
    batch[0, 0, :, :k] = cv2.resize(gray, (k, h)) / 255
    return decode(session.run(None, {spec.name: batch})[0])


def agree(votes):
    if len(votes) != 4:
        return None
    left = set(votes[:2]) - {None}
    right = set(votes[2:]) - {None}
    if left == right and len(left) == 1:
        return next(iter(left))
    return None


def read_panel(panel, sessions):
    if not isinstance(panel, np.ndarray) or panel.shape != (80, 140, 3):
        return (None,) * 4
    x = cv2.resize(panel[18:74, 37:115], (390, 280), interpolation=cv2.INTER_CUBIC)
    gray = cv2.cvtColor(x, cv2.COLOR_BGR2GRAY)
    delta = x[:, :, 2].astype(float) - x[:, :, 0].astype(float)
    color = cv2.normalize(delta, None, 0, 255, cv2.NORM_MINMAX, dtype=cv2.CV_8U)
    return tuple(infer(s, g) for s in sessions for g in (gray, color))

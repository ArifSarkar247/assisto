"""cctv-c: X3D-XS (PyTorchVideo, Apache-2.0, Kinetics-400, SHA-256 pinned
weights) -> ONNX for the Shop Box fight check (edge/shopbox/shopbox/fight.py,
onnxruntime CPU — the box has no torch). CI only (cctv-behave.yml x3donnx).

Fixed input 1 x 3 x 4 x 182 x 182 (the bench's window: 4 frames, the people's
crop made square, x3d_feats.clip_tensor). The export is accepted only when
onnxruntime's logits equal torch's on random clips (max |diff| <= 1e-3).

    python tools/cctvacc/behave/x3d_export.py --weights X3D_XS.pyth --out x3d_xs.onnx
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from x3d_feats import SIDE, load_model  # noqa: E402

TOL = 1e-3


def main(argv=None) -> int:
    import onnxruntime as ort
    import torch

    ap = argparse.ArgumentParser()
    ap.add_argument("--weights", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    net = load_model(a.weights)
    x = torch.randn(1, 3, 4, SIDE, SIDE)
    torch.onnx.export(net, x, a.out, input_names=["clip"], output_names=["logits"],
                      opset_version=17, do_constant_folding=True)
    s = ort.InferenceSession(a.out, providers=["CPUExecutionProvider"])
    rng = np.random.default_rng(3)
    worst = 0.0
    for _ in range(4):
        c = rng.normal(0, 1, (1, 3, 4, SIDE, SIDE)).astype(np.float32)
        with torch.no_grad():
            t = net(torch.from_numpy(c)).numpy()
        o = s.run(None, {"clip": c})[0]
        worst = max(worst, float(np.abs(t - o).max()))
    sha = hashlib.sha256(open(a.out, "rb").read()).hexdigest()
    info = {"onnx": os.path.basename(a.out), "sha256": sha, "bytes": os.path.getsize(a.out),
            "input": [1, 3, 4, SIDE, SIDE], "max_abs_diff_vs_torch": worst, "tol": TOL,
            "opset": 17, "torch": torch.__version__, "onnxruntime": ort.__version__}
    print(json.dumps(info, indent=1))
    with open(a.out + ".json", "w", encoding="utf-8") as f:
        json.dump(info, f, indent=1)
    if worst > TOL:
        print("ONNX logits differ from torch by %.2g > %.0e" % (worst, TOL))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

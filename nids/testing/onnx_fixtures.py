"""Build tiny ONNX test bundles (logistic model over early_v1 features). Test-only; no training."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Sequence
from pathlib import Path

from nids.features.schema import load_schema


def logistic_bundle(directory: Path, weights: Sequence[float], bias: float, version: int = 1,
                    schema_fp: str | None = None) -> Path:
    import numpy as np
    import onnx
    from onnx import TensorProto, helper, numpy_helper

    schema = load_schema("early_v1")
    n = schema.num_features
    w = numpy_helper.from_array(np.asarray(weights, dtype=np.float32).reshape(n, 1), "W")
    b = numpy_helper.from_array(np.asarray([bias], dtype=np.float32), "B")
    graph = helper.make_graph(
        [helper.make_node("MatMul", ["x", "W"], ["z0"]), helper.make_node("Add", ["z0", "B"], ["z"]),
         helper.make_node("Sigmoid", ["z"], ["p"])],
        "logistic", [helper.make_tensor_value_info("x", TensorProto.FLOAT, [None, n])],
        [helper.make_tensor_value_info("p", TensorProto.FLOAT, [None, 1])], initializer=[w, b])
    # ORT 1.20 reads IR <= 10; onnx 1.18 would default to IR 11.
    model = helper.make_model(graph, opset_imports=[helper.make_opsetid("", 17)], ir_version=10)
    onnx.checker.check_model(model)
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "model.onnx").write_bytes(model.SerializeToString())
    meta = {"name": "test_logistic", "version": version, "schema_id": "early_v1",
            "schema_fp": schema_fp or schema.fingerprint, "positive_column": 0, "kind": "TEST FIXTURE"}
    (directory / "metadata.json").write_text(json.dumps(meta))
    lines = [f"{hashlib.sha256((directory / f).read_bytes()).hexdigest()}  {f}" for f in ("model.onnx", "metadata.json")]
    (directory / "SHA256SUMS").write_text("\n".join(lines) + "\n")
    return directory


def lone_syn_detector(directory: Path) -> Path:
    """P(malicious) ~0.88 for a lone SYN (syn=1, ack=0), ~0 once ACKs are seen. Test fixture only."""
    f = {name: i for i, name in enumerate(load_schema("early_v1").names)}
    w = [0.0] * len(f)
    w[f["syn_cnt"]] = 4.0
    w[f["ack_cnt"]] = -8.0
    return logistic_bundle(directory, w, -2.0)

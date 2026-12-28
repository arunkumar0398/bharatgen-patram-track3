"""Execute the frozen v3 policy on recorded responses, with no model or labels."""
import copy
import json
from pathlib import Path
from PIL import Image
from pipeline_v3 import run_case
from pipeline import parse_object

METHODS = ("single_strong", "structured")


def exact(value):
    """JSON comparison preserving bool/int and string/number distinctions."""
    return json.dumps(value, sort_keys=True, allow_nan=False, separators=(",", ":"))


class RecordedBackend:
    def __init__(self, trace):
        if not isinstance(trace, list) or not trace:
            raise ValueError("Missing model trace")
        self.trace = trace
        self.calls = []
        self.problem = None

    def ask(self, images, prompt, limit=1024):
        index = len(self.calls)
        if index >= len(self.trace):
            self.problem = "Missing recorded call"
            raise ValueError(self.problem)
        call = self.trace[index]
        if (not isinstance(call, dict) or type(call.get("images")) is not int
                or call["images"] != len(images) or not isinstance(call.get("raw"), str)):
            self.problem = "Missing response or mismatched image count"
            raise ValueError(self.problem)
        self.calls.append(copy.deepcopy(call))
        # A malformed *recorded string* is parsed normally, including the historical "null" failure.
        return parse_object(call["raw"])

    def verify_consumed(self):
        if self.problem or len(self.calls) != len(self.trace):
            raise ValueError(self.problem or "Unconsumed recorded calls")


def replay_record(source, images, method):
    if method not in METHODS:
        raise ValueError("Unknown method")
    backend = RecordedBackend(source.get("calls"))
    reconstructed = run_case(backend, images, method)
    # The frozen policy catches exceptions; trace integrity must still propagate.
    backend.verify_consumed()
    for key in ("route", "state", "reasons", "evidence", "calls"):
        if key not in source or exact(reconstructed[key]) != exact(source[key]):
            raise ValueError(f"Raw replay mismatch: {method}/{source.get('case_id')}/{key}")
    reconstructed["case_id"] = source["case_id"]
    # Reuse recorded case wall time only as historical telemetry, not CPU replay latency.
    reconstructed["seconds"] = source["seconds"]
    return reconstructed


def replay_predictions(bundle, cases, predictions):
    if set(predictions) != set(METHODS):
        raise ValueError("Unexpected method set")
    reconstructed = {}
    for method in METHODS:
        rows = predictions[method]
        ids = [r["case_id"] for r in rows]
        if len(ids) != len(set(ids)) or set(ids) != set(cases):
            raise ValueError("Missing, duplicate or unknown case ID")
        results = []
        for row in rows:
            cid = row["case_id"]
            images = []
            for name in ("dispatch.png", "receipt.png"):
                if name in cases[cid]["images"]:
                    with Image.open(Path(bundle) / "inputs" / cid / name) as image:
                        images.append(image.convert("RGB"))
            results.append(replay_record(row, images, method))
        reconstructed[method] = results
    return reconstructed

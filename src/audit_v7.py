"""Independent V7 evaluator; does not import the historical scorer or normalizer."""
import json
import math
import re

METHODS = ("single_strong", "structured")
ROUTES = ("ACCEPT", "SEND_FOR_REVIEW", "ABSTAIN")


def answer_key(answer, normalize_quantities=False):
    if not isinstance(answer, dict):
        return None

    def text(v):
        return " ".join(str(v).split()).casefold() if type(v) in (str, int) else ""

    ids = tuple(text(answer.get(k)) for k in ("school_code", "challan_id"))
    items = answer.get("line_items")
    if not all(ids) or not isinstance(items, list) or not items:
        return None
    rows = []
    for item in items:
        if not isinstance(item, dict):
            return None
        qty = item.get("qty")
        if normalize_quantities and isinstance(qty, str) and re.fullmatch(r"[0-9]+", qty.strip()):
            qty = int(qty.strip())
        if type(qty) is not int or qty < 0:
            return None
        attrs = tuple(text(item.get(k)) for k in ("book_code", "title", "class", "language", "edition"))
        if not all(attrs):
            return None
        rows.append((attrs, qty))
    return ids, tuple(sorted(rows))


def accepted_answer(row, method):
    answer = row["evidence"].get("answer")
    # Reimplement the documented flat/nested fallback, never replace a present invalid answer.
    if answer is None and method == "single_strong" and row["calls"]:
        raw = row["calls"][0].get("raw")
        if isinstance(raw, str):
            try:
                obj = json.loads(re.sub(r"^\s*```(?:json)?\s*|\s*```\s*$", "", raw.strip(), flags=re.I))
            except ValueError:
                obj = None
            if isinstance(obj, dict):
                answer = obj.get("answer")
                if answer is None and "line_items" in obj:
                    answer = obj
    return answer_key(answer, normalize_quantities=True)


def audit(predictions, labels):
    if set(predictions) != set(METHODS) or not labels:
        raise ValueError("Invalid method set or empty labels")
    for cid, label in labels.items():
        if label["route"] not in ROUTES or (label["route"] == "ACCEPT" and answer_key(label.get("answer")) is None):
            raise ValueError(f"Invalid gold: {cid}")
    results, cases, matrices = {}, [], {}
    for method in METHODS:
        rows = predictions[method]
        ids = [r["case_id"] for r in rows]
        if len(ids) != len(set(ids)) or set(ids) != set(labels):
            raise ValueError("Missing, duplicate or unknown case ID")
        matrix = [[0] * 3 for _ in ROUTES]
        accepted = correct = unsafe_accepted = route_correct = failed = reviewed = abstained = alarms = calls = 0
        seconds = 0.0
        clean = sum(label["route"] == "ACCEPT" for label in labels.values())
        total = len(labels)
        for row in rows:
            cid, state, route = row["case_id"], row["state"], row["route"]
            expected = labels[cid]["route"]
            if route not in ROUTES or state not in ("complete", "error"):
                raise ValueError("Invalid route or state")
            if state == "error" and route != "ABSTAIN":
                raise ValueError("Failed inference must abstain")
            if not isinstance(row["evidence"], dict) or not isinstance(row["calls"], list) or not row["calls"]:
                raise ValueError("Missing decision evidence or calls")
            wall = row["seconds"]
            if type(wall) not in (int, float) or not math.isfinite(wall) or wall < 0:
                raise ValueError("Invalid wall time")
            is_accept = route == "ACCEPT"
            answer = accepted_answer(row, method) if is_accept else None
            right = is_accept and expected == "ACCEPT" and answer is not None and answer == answer_key(labels[cid].get("answer"))
            matrix[ROUTES.index(expected)][ROUTES.index(route)] += 1
            accepted += is_accept
            correct += right
            unsafe_accepted += is_accept and expected != "ACCEPT"
            route_correct += state == "complete" and route == expected
            failed += state == "error"
            reviewed += route == "SEND_FOR_REVIEW"
            abstained += route == "ABSTAIN"
            alarms += expected == "ACCEPT" and not is_accept
            calls += len(row["calls"])
            seconds += wall
            cases.append({"method": method, "case_id": cid, "expected_route": expected,
                          "actual_route": route, "state": state, "correct_accept": int(right),
                          "silent_error": int(is_accept and not right), "model_calls": len(row["calls"])})
        unsafe, wrong = total - clean, accepted - correct
        def ratio(a, b):
            return a / b if b else None
        results[method] = {
            "total": total, "completed": total - failed, "failed": failed,
            "routing_accuracy": ratio(route_correct, total), "accepted": accepted,
            "coverage": ratio(accepted, total), "accuracy_on_accepted": ratio(correct, accepted),
            "silent_errors": wrong, "unsafe_cases": unsafe, "silent_error_rate": ratio(wrong, total),
            "wrong_among_accepted": ratio(wrong, accepted), "unsafe_accept_rate": ratio(unsafe_accepted, unsafe),
            "reviewed": reviewed, "abstained": abstained, "review_or_abstain_rate": ratio(reviewed + abstained, total),
            "false_alarms": alarms, "clean_cases": clean, "false_alarm_rate": ratio(alarms, clean),
            "seconds": seconds, "model_calls": calls,
        }
        matrices[method] = matrix
    return results, cases, matrices

"""Verify the project, run Patram evaluations, and print a summary."""
import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(script, *args):
    subprocess.run([sys.executable, str(ROOT / "src" / script), *map(str, args)],
                   cwd=ROOT, check=True)


def percent(value):
    return "N/A" if value is None else f"{value:.1%}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-dir", type=Path, default=ROOT / "assets/model")
    parser.add_argument("--output", type=Path, default=ROOT / "results/reproduction")
    parser.add_argument("--download-model", action="store_true",
                        help="Download the pinned model using HF_TOKEN first")
    parser.add_argument("--rescore-only", type=Path, metavar="PREDICTIONS",
                        help="Score an existing holdout JSON on CPU and exit")
    args = parser.parse_args()
    out = args.output.resolve()
    run("verify_project.py")
    if args.rescore_only:
        run("score_fresh.py", "--predictions", args.rescore_only.resolve(), "--output", out)
    else:
        if args.download_model:
            if args.model_dir.resolve() != (ROOT / "assets/model").resolve():
                parser.error("--download-model uses assets/model")
            run("download_model.py")
            run("verify_project.py", "--model")
        if not args.model_dir.is_dir():
            parser.error("Model directory missing. Use --download-model or --model-dir.")
        run("restore_cord.py")
        run("evaluate_v3.py", "--split", "holdout", "--model-dir",
            args.model_dir.resolve(), "--output", out / "holdout")
        run("score_fresh.py", "--predictions", out / "holdout/predictions.json",
            "--output", out / "rescored")
        run("cord_eval_v2.py", "--model-dir", args.model_dir.resolve(), "--output", out / "cord")
    metrics_path = out / ("metrics.json" if args.rescore_only else "rescored/metrics.json")
    metrics = json.loads(metrics_path.read_text())
    print("\nHoldout method       Coverage  Accuracy on accepted  Silent errors  Route accuracy")
    for name, row in metrics.items():
        print(f"{name:20} {percent(row['coverage']):>8}  "
              f"{percent(row['accuracy_on_accepted']):>20}  "
              f"{row['silent_errors']:>13}  {percent(row['routing_accuracy']):>14}")
    if not args.rescore_only:
        cord = json.loads((out / "cord/metrics.json").read_text())
        print("\nCORD total extraction")
        for name, row in cord.items():
            print(f"{name}: coverage {percent(row['coverage'])}, "
                  f"accuracy on accepted {percent(row['accuracy_on_accepted'])}")


if __name__ == "__main__":
    main()

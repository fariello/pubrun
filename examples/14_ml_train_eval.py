#!/usr/bin/env python3
"""Test 14: Offline Machine Learning (ML) training and evaluation workflow.

Demonstrates an offline training and evaluation comparison between a baseline
variant and a tuned variant using only the Python standard library and pubrun.

Workflow and real-world mapping:
- Synthetic data generation inside ``pubrun.phase("data_prep")`` stands for
  loading and preparing a training dataset.
- A pure-Python gradient-descent loop inside ``pubrun.phase("train")`` with
  ``pubrun.annotate("hyperparameters", ...)`` stands for training a model in
  a framework such as PyTorch or scikit-learn.
- Evaluation inside ``pubrun.phase("eval")`` with ``pubrun.annotate``,
  ``pubrun.register_output`` on ``<variant>/model.json``, and
  ``pubrun.report("eval_summary", ...)`` stands for computing validation
  metrics and registering a saved model checkpoint.
- ``pubrun.diff(baseline_dir, tuned_dir)`` and
  ``pubrun diff <baseline_dir> <tuned_dir> --json`` compare the two manifests
  together with phase-timing and ``data_files`` diff extensions. Annotations
  are stored in ``events.jsonl`` rather than the manifest, so hyperparameter
  and metric values are read from each run's ``eval_summary.json``.
"""
import json
from pathlib import Path
import subprocess
import sys

import pubrun.noauto as pubrun

EPOCHS = 150
NUM_POINTS = 50
REQUIRED_PHASES = {"data_prep", "train", "eval"}


def _fail(message, stderr=""):
    sys.stderr.write("ERROR: %s\n" % message)
    if stderr:
        sys.stderr.write("Captured stderr:\n%s\n" % stderr)
    sys.exit(1)


def _generate_dataset(num_points):
    """Generate deterministic (x, y) points on y = 2x + 1."""
    points = []
    for index in range(num_points):
        x_val = index / float(num_points)
        y_val = 2.0 * x_val + 1.0
        points.append((x_val, y_val))
    return points


def _train_linear_model(points, learning_rate, epochs):
    """Fit y = weight * x + bias with batch gradient descent."""
    weight = 0.0
    bias = 0.0
    count = float(len(points))
    for _ in range(epochs):
        grad_w = 0.0
        grad_b = 0.0
        for x_val, y_val in points:
            error = (weight * x_val + bias) - y_val
            grad_w += error * x_val
            grad_b += error
        weight -= learning_rate * (2.0 / count) * grad_w
        bias -= learning_rate * (2.0 / count) * grad_b
    return weight, bias


def _compute_mse(points, weight, bias):
    """Compute Mean Squared Error (MSE) on the dataset."""
    total_sq_error = 0.0
    for x_val, y_val in points:
        error = (weight * x_val + bias) - y_val
        total_sq_error += error * error
    return total_sq_error / float(len(points))


def _run_variant(variant, learning_rate, epochs):
    """Run one tracked training and evaluation variant and return its run_dir."""
    variant_dir = Path(variant)
    variant_dir.mkdir(parents=True, exist_ok=True)
    model_path = variant_dir / "model.json"

    with pubrun.tracked_run() as active:
        run_dir = getattr(getattr(active, "run_tracker", active), "run_dir", None)

        with pubrun.phase("data_prep"):
            points = _generate_dataset(NUM_POINTS)

        with pubrun.phase("train"):
            pubrun.annotate(
                "hyperparameters",
                variant=variant,
                learning_rate=learning_rate,
                epochs=epochs,
            )
            weight, bias = _train_linear_model(points, learning_rate, epochs)

        with pubrun.phase("eval"):
            mse = _compute_mse(points, weight, bias)
            pubrun.annotate("validation", variant=variant, mse=mse)

        model_payload = {
            "variant": variant,
            "weight": weight,
            "bias": bias,
            "learning_rate": learning_rate,
            "epochs": epochs,
            "mse": mse,
        }
        model_path.write_text(
            json.dumps(model_payload, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
        pubrun.register_output(str(model_path), label="%s_model" % variant, level="hash")

        pubrun.report(
            "eval_summary",
            {
                "variant": variant,
                "learning_rate": learning_rate,
                "epochs": epochs,
                "mse": mse,
            },
        )

    if not run_dir:
        _fail("Tracked run for variant %r did not expose run_dir" % variant)
    return str(Path(run_dir).resolve())


def main():
    print("Testing 14_ml_train_eval...")

    baseline_dir = _run_variant("baseline", learning_rate=0.01, epochs=EPOCHS)
    tuned_dir = _run_variant("tuned", learning_rate=0.05, epochs=EPOCHS)

    # Compare manifests with the Python API.
    api_diff = pubrun.diff(baseline_dir, tuned_dir)
    if not isinstance(api_diff, dict):
        _fail("pubrun.diff() returned %r instead of dict" % type(api_diff))
    expected_keys = {"added", "removed", "modified", "same"}
    missing_keys = expected_keys - set(api_diff.keys())
    if missing_keys:
        _fail("pubrun.diff() missing expected keys: %r" % sorted(missing_keys))

    # Compare the same runs with the CLI in JSON mode to verify phase timing
    # and data_files extensions.
    cmd = [sys.executable, "-m", "pubrun", "diff", baseline_dir, tuned_dir, "--json"]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        _fail("pubrun diff --json exited with status %d" % result.returncode, result.stderr)

    try:
        payload = json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        _fail("Invalid JSON from pubrun diff --json: %s" % exc, result.stderr)

    extensions = payload.get("extensions") or {}
    phase_timing = extensions.get("phase_timing") or {}
    phases = phase_timing.get("phases") or []
    phase_names = {
        entry["name"]
        for entry in phases
        if isinstance(entry, dict) and "name" in entry
    }
    if not REQUIRED_PHASES.issubset(phase_names):
        _fail(
            "Expected phases %r in diff extensions; got %r"
            % (sorted(REQUIRED_PHASES), sorted(phase_names))
        )

    data_files_ext = extensions.get("data_files") or {}
    if data_files_ext.get("available") is not True:
        _fail(
            "Expected extensions.data_files.available to be True; got %r"
            % data_files_ext
        )

    # Read eval_summary.json from both run directories and compare MSE.
    baseline_summary_path = Path(baseline_dir) / "eval_summary.json"
    tuned_summary_path = Path(tuned_dir) / "eval_summary.json"
    if not baseline_summary_path.is_file() or not tuned_summary_path.is_file():
        _fail(
            "Missing eval_summary.json in %s or %s"
            % (baseline_summary_path, tuned_summary_path)
        )

    baseline_summary = json.loads(baseline_summary_path.read_text(encoding="utf-8"))
    tuned_summary = json.loads(tuned_summary_path.read_text(encoding="utf-8"))
    baseline_mse = baseline_summary["mse"]
    tuned_mse = tuned_summary["mse"]
    if not (tuned_mse < baseline_mse):
        _fail(
            "Expected tuned MSE (%r) < baseline MSE (%r)"
            % (tuned_mse, baseline_mse)
        )

    print("  phases: %s" % sorted(phase_names))
    print(
        "  baseline (eval_summary.json): lr=%s, mse=%.6f"
        % (baseline_summary["learning_rate"], baseline_mse)
    )
    print(
        "  tuned (eval_summary.json):    lr=%s, mse=%.6f"
        % (tuned_summary["learning_rate"], tuned_mse)
    )
    print("[PASS] PASS: 14_ml_train_eval.py")


if __name__ == "__main__":
    main()

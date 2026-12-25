"""
Benchmark: does the multi-sensor fusion engine (services/fusion_service.py)
actually improve over the best single sensor, in simulation?

This is a Monte Carlo simulation, not a live multi-sensor field trial —
this environment has no camera/HackRF/Wi-Fi-monitor hardware attached, so
there is no way to generate a real synchronized three-sensor dataset here.
Instead, each modality's per-trial detection behaviour is drawn from a
Bernoulli model parameterized as follows, and the source of every
parameter is stated explicitly so the reader can judge how much to trust
each one:

  - RF (vision-independent): true-positive / false-positive rates are
    taken DIRECTLY from this project's own benchmark_rf_detection.py
    results (results/rf_detection_benchmark.csv) at a sampled SNR per
    trial (simulating varying drone distance/orientation) — measured, not
    assumed.
  - Wi-Fi: true-positive rate is taken DIRECTLY from this project's own
    benchmark_wifi_classification.py "fully stealthed" scenario, at a
    per-trial randomly chosen evasion fraction (simulating that only some
    operators randomize MAC+SSID) — measured, not assumed. False-positive
    rate is fixed at 0, matching the measured precision=1.0 result.
  - Vision (YOLO): this environment has no camera, so a live measurement
    is not possible here. TPR/FPR are LITERATURE-INFORMED placeholders
    (TPR≈0.85/FPR≈0.05 in good lighting, degrading per Mandal et al. 2020's
    reported ~60% accuracy drop in heavy fog/adverse conditions) rather
    than values measured by this project — this is stated plainly in the
    paper, not presented as an original measurement.

For each of N_TRIALS Monte Carlo trials:
  1. Ground truth drone-present is sampled (p=0.5).
  2. Each modality may or may not have reported in this trial (simulating
     operational reality: the camera might not be pointed at the drone,
     no RF capture was taken, etc.) — MODALITY_AVAILABILITY controls this.
  3. For an available modality, a detection confidence is sampled given
     ground truth using that modality's measured/assumed TPR or FPR.
  4. fuse_detections() combines whichever modalities reported.
  5. The fused verdict and each individual modality's own verdict (where
     available) are scored against ground truth.

Run: `python research/benchmark_fusion.py` after running the two
benchmarks above at least once (it reads their CSVs).
"""

import csv
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))
from services.fusion_service import fuse_detections  # noqa: E402

RESULTS_DIR = os.path.join(os.path.dirname(__file__), "results")
N_TRIALS = 2000
RANDOM_SEED = 11

# Literature-informed (NOT measured in this project — no camera hardware here).
VISION_TPR_GOOD = 0.85
VISION_TPR_ADVERSE = 0.35   # fog/night/long-range, per Mandal et al. 2020
VISION_FPR = 0.05
P_ADVERSE_CONDITIONS = 0.3

# Fraction of trials where drone operator is assumed to be evading MAC/SSID detection.
P_WIFI_EVASION = 0.3

MODALITY_AVAILABILITY = {"vision": 0.7, "rf": 0.6, "wifi": 0.6}  # how often each sensor reports at all


def _load_rf_curve() -> list[dict]:
    path = os.path.join(RESULTS_DIR, "rf_detection_benchmark.csv")
    with open(path) as f:
        return list(csv.DictReader(f))


def _load_wifi_curve() -> list[dict]:
    path = os.path.join(RESULTS_DIR, "wifi_classification_benchmark.csv")
    with open(path) as f:
        rows = list(csv.DictReader(f))
    return [r for r in rows if r["scenario"] == "mac_and_ssid"]


def _nearest(rows: list[dict], key: str, target: float) -> dict:
    return min(rows, key=lambda r: abs(float(r[key]) - target))


def simulate_rf(rng: random.Random, rf_curve: list[dict], drone_present: bool) -> float:
    snr = rng.uniform(-20, 18)  # simulated distance/orientation variability
    row = _nearest(rf_curve, "snr_db", snr)
    rate = float(row["detection_rate"]) if drone_present else float(row["false_positive_rate"])
    detected = rng.random() < rate
    return 0.9 if detected else 0.05


def simulate_wifi(rng: random.Random, wifi_curve: list[dict], drone_present: bool) -> float:
    if not drone_present:
        return 0.05 if rng.random() < 0.0 else 0.0  # measured precision=1.0 -> ~0 FPR
    evasion_fraction = rng.uniform(0, 1) if rng.random() < P_WIFI_EVASION else 0.0
    row = _nearest(wifi_curve, "randomization_fraction", evasion_fraction)
    recall = float(row["recall"])
    detected = rng.random() < recall
    return 0.9 if detected else 0.1


def simulate_vision(rng: random.Random, drone_present: bool) -> float:
    if not drone_present:
        return 0.9 if rng.random() < VISION_FPR else 0.05
    adverse = rng.random() < P_ADVERSE_CONDITIONS
    tpr = VISION_TPR_ADVERSE if adverse else VISION_TPR_GOOD
    return 0.9 if rng.random() < tpr else 0.1


def run_benchmark() -> dict:
    rng = random.Random(RANDOM_SEED)
    rf_curve = _load_rf_curve()
    wifi_curve = _load_wifi_curve()

    approaches = ["fused", "vision_only", "rf_only", "wifi_only"]
    # "conditional" counters only score a sensor on trials where it actually
    # reported (its own best-case performance in isolation); "operational"
    # counters score every one of the N_TRIALS trials, treating a trial
    # where that sensor was unavailable as a miss — i.e. the real-world
    # consequence of relying on one sensor that isn't always running.
    counters = {kind: {name: {"tp": 0, "fp": 0, "tn": 0, "fn": 0} for name in approaches}
                for kind in ("conditional", "operational")}

    def _score(kind: str, name: str, predicted: bool, actual: bool):
        c = counters[kind][name]
        if predicted and actual:
            c["tp"] += 1
        elif predicted and not actual:
            c["fp"] += 1
        elif not predicted and not actual:
            c["tn"] += 1
        else:
            c["fn"] += 1

    for _ in range(N_TRIALS):
        drone_present = rng.random() < 0.5

        vision_available = rng.random() < MODALITY_AVAILABILITY["vision"]
        rf_available = rng.random() < MODALITY_AVAILABILITY["rf"]
        wifi_available = rng.random() < MODALITY_AVAILABILITY["wifi"]

        detection_stats = None
        if vision_available:
            conf = simulate_vision(rng, drone_present)
            detection_stats = {"total": 5, "avg_confidence": conf, "latest_detection": {}}

        rf_result = None
        if rf_available:
            conf = simulate_rf(rng, rf_curve, drone_present)
            rf_result = {"confidence": conf, "drone_activity_detected": conf >= 0.5, "peaks": [{}]}

        wifi_summary = None
        if wifi_available:
            conf = simulate_wifi(rng, wifi_curve, drone_present)
            wifi_summary = {"total_scanned": 3, "highest_confidence": conf, "counts": {}, "highest_confidence_network": {}}

        fused = fuse_detections(detection_stats=detection_stats, rf_result=rf_result,
                                 wifi_classification_summary=wifi_summary)
        fused_predicted = fused["verdict"] in ("confirmed_drone", "suspected_drone")
        _score("conditional", "fused", fused_predicted, drone_present)
        _score("operational", "fused", fused_predicted, drone_present)  # fused always "available"

        vision_pred = detection_stats["avg_confidence"] >= 0.4 if vision_available else False
        rf_pred = rf_result["confidence"] >= 0.4 if rf_available else False
        wifi_pred = wifi_summary["highest_confidence"] >= 0.4 if wifi_available else False

        if vision_available:
            _score("conditional", "vision_only", vision_pred, drone_present)
        if rf_available:
            _score("conditional", "rf_only", rf_pred, drone_present)
        if wifi_available:
            _score("conditional", "wifi_only", wifi_pred, drone_present)

        # Operational: unavailable sensor contributes no alert this trial
        # (predicted=False) — this is the real cost of single-sensor downtime.
        _score("operational", "vision_only", vision_pred, drone_present)
        _score("operational", "rf_only", rf_pred, drone_present)
        _score("operational", "wifi_only", wifi_pred, drone_present)

    def _metrics_for(c: dict) -> dict:
        n = sum(c.values())
        precision = c["tp"] / (c["tp"] + c["fp"]) if (c["tp"] + c["fp"]) else 0.0
        recall = c["tp"] / (c["tp"] + c["fn"]) if (c["tp"] + c["fn"]) else 0.0
        f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0.0
        accuracy = (c["tp"] + c["tn"]) / n if n else 0.0
        false_alarm_rate = c["fp"] / (c["fp"] + c["tn"]) if (c["fp"] + c["tn"]) else 0.0
        return {
            "n_trials_scored": n, **c,
            "precision": round(precision, 3), "recall": round(recall, 3),
            "f1": round(f1, 3), "accuracy": round(accuracy, 3),
            "false_alarm_rate": round(false_alarm_rate, 3),
        }

    return {
        kind: {name: _metrics_for(c) for name, c in counters[kind].items()}
        for kind in ("conditional", "operational")
    }


def save_csv(results: dict) -> str:
    os.makedirs(RESULTS_DIR, exist_ok=True)
    path = os.path.join(RESULTS_DIR, "fusion_benchmark.csv")
    fieldnames = ["comparison_kind", "approach", "n_trials_scored", "tp", "fp", "tn", "fn",
                  "precision", "recall", "f1", "accuracy", "false_alarm_rate"]
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for kind, approaches in results.items():
            for name, row in approaches.items():
                writer.writerow({"comparison_kind": kind, "approach": name, **row})
    return path


def save_plot(results: dict):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        return None
    labels = ["vision_only", "rf_only", "wifi_only", "fused"]
    display = ["Vision only", "RF only", "Wi-Fi only", "Fused (all 3)"]

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5), sharey=True)
    for ax, kind, title in zip(
        axes,
        ("conditional", "operational"),
        ("(a) Scored only when each sensor reported\n(best-case, in isolation)",
         "(b) Scored over ALL trials\n(sensor downtime counted as a miss)"),
    ):
        f1s = [results[kind][k]["f1"] for k in labels]
        bars = ax.bar(range(len(labels)), f1s, color=["#8ecae6", "#8ecae6", "#8ecae6", "#023047"])
        ax.set_xticks(range(len(labels)))
        ax.set_xticklabels(display, rotation=15, fontsize=8)
        ax.set_ylim(0, 1.05)
        for i, v in enumerate(f1s):
            ax.text(i, v + 0.02, f"{v:.2f}", ha="center", fontsize=9)
        ax.set_title(title, fontsize=9)
    axes[0].set_ylabel("F1 score")
    fig.suptitle(f"Fused vs. single-sensor detection performance\n"
                 f"(Monte Carlo simulation, {N_TRIALS} trials, 50% base rate)")
    fig.tight_layout()
    path = os.path.join(RESULTS_DIR, "fusion_benchmark.png")
    fig.savefig(path, dpi=150)
    return path


if __name__ == "__main__":
    results = run_benchmark()
    for kind in ("conditional", "operational"):
        print(f"\n-- {kind} comparison --")
        for name, r in results[kind].items():
            print(f"  {name:12s} n={r['n_trials_scored']:4d}  precision={r['precision']}  "
                  f"recall={r['recall']}  f1={r['f1']}  accuracy={r['accuracy']}  "
                  f"false_alarm_rate={r['false_alarm_rate']}")
    csv_path = save_csv(results)
    plot_path = save_plot(results)
    print(f"\nSaved: {csv_path}")
    if plot_path:
        print(f"Saved: {plot_path}")

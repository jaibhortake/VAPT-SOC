"""
Benchmark: Wi-Fi drone-classification engine — precision/recall/F1, and an
ablation showing the effect of MAC-address randomization (a documented
real-world limitation: see project literature review, Shi & Cartwright
2021, on newer drone firmware randomizing MAC addresses).

Labelled dataset construction
------------------------------
Positive class (drone): real OUI prefixes pulled directly from this
repo's own latest_oui_lookup.json for DJI/Parrot/Autel/Skydio/Yuneec,
paired with SSIDs sampled from the same naming-convention patterns the
classification engine itself checks (services/classification_service.py
SSID_PATTERNS) at randomized RSSI.

Negative class (non-drone): a random sample of 200 *other* OUI entries
from the same latest_oui_lookup.json (routers, phones, laptops, IoT —
whatever manufacturers are present) paired with generic consumer SSIDs,
at randomized RSSI.

This is a synthetic-but-grounded-in-real-data benchmark: the OUI values
are real vendor-assigned prefixes from the project's own database, not
invented strings, and the SSID patterns are exactly what the engine under
test checks (standard construct validity for this type of rule-based
engine — testing whether the stated rules behave as specified on the
inputs they target before generalizing to live-air traffic).

Adversarial negative subset
----------------------------
The negatives above are built to never match the engine's own SSID/OUI
rules, which makes the original precision=1.0 a tautology of the test
design rather than evidence the engine resists false positives. To test
that honestly, ADVERSARIAL_SSID_NEGATIVES adds non-drone networks whose
SSID itself matches the engine's drone-manufacturer SSID prefixes (e.g.
"DJI_Guest_Home", "Mavic_Cafe_42" — plausible real-world SSIDs a neighbor
or business could choose, that still start with a manufacturer prefix the
engine's regexes key on), and ADVERSARIAL_MAC_SPOOF_NEGATIVES adds
non-drone networks with a generic SSID paired with a *borrowed* real
drone-manufacturer OUI (modelling a spoofed/borrowed MAC vendor prefix,
e.g. "MyMavicBackup" on a DJI OUI). Both subsets are true non-drone
negatives by construction/label, so any detection on them is a genuine
false positive, not a construct-validity artifact.

Run: `python research/benchmark_wifi_classification.py` from the backend/'s
parent with the VAPT-SOC/backend venv active.
"""

import csv
import json
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))
from services.classification_service import classify_network  # noqa: E402

BACKEND_DIR = os.path.join(os.path.dirname(__file__), "..", "backend")
RESULTS_DIR = os.path.join(os.path.dirname(__file__), "results")

DRONE_SSID_TEMPLATES = [
    "MAVIC-{n}", "DJI-{n}", "PHANTOM-{n}", "TELLO-{n}",
    "ANAFI-{n}", "Parrot-Bebop-{n}", "Skydio-{n}", "AUTEL-{n}", "EVO-{n}", "Yuneec-{n}",
]
DRONE_VENDOR_MARKERS = ("DJI", "SZ DJI", "PARROT", "AUTEL", "SKYDIO", "YUNEEC")
GENERIC_SSID_TEMPLATES = [
    "HomeWifi-{n}", "NETGEAR{n}", "TP-Link_{n}", "ATT-Fiber-{n}",
    "Office-Guest-{n}", "Linksys{n}", "Starbucks-WiFi",
]

N_POSITIVE = 150
N_NEGATIVE = 150
RANDOM_SEED = 7

# SSID templates that are themselves non-drone networks (a neighbor's guest
# network, a cafe's SSID, a backup-router name, ...) but happen to start
# with one of the engine's own drone-manufacturer SSID prefixes.
ADVERSARIAL_SSID_NEGATIVES = [
    "DJI_Guest_Home", "DJI-FreeWifi-{n}", "Mavic_Cafe_{n}", "MAVIC-Backup-{n}",
    "ANAFI_Neighbors_{n}", "Skydio_Clubhouse_{n}", "TELLO_Study_Room_{n}",
    "PHANTOM-GuestNet-{n}",
]
# SSID templates with no drone-like keyword at all, used with a *borrowed*
# drone-manufacturer OUI to simulate a spoofed/randomized MAC vendor prefix.
ADVERSARIAL_MAC_SPOOF_SSIDS = [
    "MyMavicBackup", "HomeRouter-{n}", "GuestNetwork-{n}", "FamilyWifi-{n}",
]
N_ADVERSARIAL_SSID = 30
N_ADVERSARIAL_MAC_SPOOF = 30


def _load_oui_db() -> dict:
    with open(os.path.join(BACKEND_DIR, "latest_oui_lookup.json")) as f:
        return json.load(f)


def _random_mac_suffix(rng: random.Random) -> str:
    return ":".join(f"{rng.randint(0, 255):02X}" for _ in range(3))


def build_dataset(rng: random.Random) -> list[dict]:
    oui_db = _load_oui_db()
    drone_ouis = [k for k, v in oui_db.items() if any(m in v.upper() for m in DRONE_VENDOR_MARKERS)]
    non_drone_ouis = [k for k, v in oui_db.items() if not any(m in v.upper() for m in DRONE_VENDOR_MARKERS)]

    dataset = []
    for i in range(N_POSITIVE):
        ssid = rng.choice(DRONE_SSID_TEMPLATES).format(n=rng.randint(100, 999))
        oui = rng.choice(drone_ouis).replace("-", ":")
        rssi = rng.uniform(-90, -40)
        dataset.append({
            "SSID": ssid, "BSSID": f"{oui}:{_random_mac_suffix(rng)}",
            "SIGNAL": rssi, "label": "drone", "mac_randomized": False,
        })

    for i in range(N_NEGATIVE):
        ssid = rng.choice(GENERIC_SSID_TEMPLATES).format(n=rng.randint(100, 999))
        oui = rng.choice(non_drone_ouis).replace("-", ":")
        rssi = rng.uniform(-90, -40)
        dataset.append({
            "SSID": ssid, "BSSID": f"{oui}:{_random_mac_suffix(rng)}",
            "SIGNAL": rssi, "label": "non_drone", "mac_randomized": False,
        })
    return dataset


def build_adversarial_negatives(rng: random.Random) -> list[dict]:
    """Harder non-drone negatives designed to probe the engine's own
    matching rules directly (see module docstring)."""
    oui_db = _load_oui_db()
    drone_ouis = [k for k, v in oui_db.items() if any(m in v.upper() for m in DRONE_VENDOR_MARKERS)]
    non_drone_ouis = [k for k, v in oui_db.items() if not any(m in v.upper() for m in DRONE_VENDOR_MARKERS)]

    dataset = []
    for _ in range(N_ADVERSARIAL_SSID):
        ssid = rng.choice(ADVERSARIAL_SSID_NEGATIVES).format(n=rng.randint(100, 999))
        oui = rng.choice(non_drone_ouis).replace("-", ":")
        dataset.append({
            "SSID": ssid, "BSSID": f"{oui}:{_random_mac_suffix(rng)}",
            "SIGNAL": rng.uniform(-90, -40), "label": "non_drone",
            "adversarial_vector": "ssid_keyword",
        })

    for _ in range(N_ADVERSARIAL_MAC_SPOOF):
        ssid = rng.choice(ADVERSARIAL_MAC_SPOOF_SSIDS).format(n=rng.randint(100, 999))
        oui = rng.choice(drone_ouis).replace("-", ":")  # borrowed/spoofed drone-vendor OUI
        dataset.append({
            "SSID": ssid, "BSSID": f"{oui}:{_random_mac_suffix(rng)}",
            "SIGNAL": rng.uniform(-90, -40), "label": "non_drone",
            "adversarial_vector": "mac_spoof",
        })
    return dataset


def apply_mac_randomization(dataset: list[dict], rng: random.Random, fraction: float,
                             also_genericize_ssid: bool = False) -> list[dict]:
    """Simulate newer-firmware MAC randomization on a fraction of the
    *drone* samples: replace their OUI with a random (non-drone) locally-
    administered-style prefix.

    With also_genericize_ssid=False (the default "MAC-only randomization"
    scenario), the SSID is left untouched — this models a drone whose MAC
    is randomized but which still broadcasts its stock, recognizable SSID.

    With also_genericize_ssid=True (the "fully stealthed" scenario), the
    SSID is *also* replaced with a generic, non-matching name — modelling
    an operator who has both randomized the MAC and renamed the SSID away
    from the manufacturer default. This isolates what OUI/SSID-only
    detection can and cannot do, independent of any single ablation axis.
    """
    out = []
    for row in dataset:
        row = dict(row)
        if row["label"] == "drone" and rng.random() < fraction:
            random_oui = f"{rng.choice('26AE')}2:{rng.randint(0,255):02X}:{rng.randint(0,255):02X}"
            row["BSSID"] = f"{random_oui}:{_random_mac_suffix(rng)}"
            row["mac_randomized"] = True
            if also_genericize_ssid:
                row["SSID"] = rng.choice(GENERIC_SSID_TEMPLATES).format(n=rng.randint(100, 999))
                row["ssid_genericized"] = True
        out.append(row)
    return out


def evaluate(dataset: list[dict]) -> dict:
    tp = fp = tn = fn = 0
    for row in dataset:
        result = classify_network(row)
        predicted_drone = result["classification"] in ("known_drone", "suspected_drone")
        actual_drone = row["label"] == "drone"
        if predicted_drone and actual_drone:
            tp += 1
        elif predicted_drone and not actual_drone:
            fp += 1
        elif not predicted_drone and not actual_drone:
            tn += 1
        else:
            fn += 1

    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0.0
    return {
        "tp": tp, "fp": fp, "tn": tn, "fn": fn,
        "precision": round(precision, 3), "recall": round(recall, 3), "f1": round(f1, 3),
        "accuracy": round((tp + tn) / len(dataset), 3),
    }


def run_benchmark() -> list[dict]:
    rng = random.Random(RANDOM_SEED)
    base_dataset = build_dataset(rng)

    rows = []
    print("-- Scenario A: MAC randomized, SSID left at stock manufacturer naming --")
    for randomization_fraction in (0.0, 0.25, 0.5, 0.75, 1.0):
        dataset = apply_mac_randomization(base_dataset, random.Random(RANDOM_SEED), randomization_fraction,
                                           also_genericize_ssid=False)
        metrics = evaluate(dataset)
        metrics["scenario"] = "mac_only"
        metrics["randomization_fraction"] = randomization_fraction
        rows.append(metrics)
        print(f"  {randomization_fraction:.0%}: precision={metrics['precision']} "
              f"recall={metrics['recall']} f1={metrics['f1']}")

    print("-- Scenario B: MAC randomized AND SSID renamed to a generic, non-matching name --")
    for randomization_fraction in (0.0, 0.25, 0.5, 0.75, 1.0):
        dataset = apply_mac_randomization(base_dataset, random.Random(RANDOM_SEED), randomization_fraction,
                                           also_genericize_ssid=True)
        metrics = evaluate(dataset)
        metrics["scenario"] = "mac_and_ssid"
        metrics["randomization_fraction"] = randomization_fraction
        rows.append(metrics)
        print(f"  {randomization_fraction:.0%}: precision={metrics['precision']} "
              f"recall={metrics['recall']} f1={metrics['f1']}")

    print("-- Scenario C: adversarial negatives (SSID-keyword and MAC-spoof vectors) --")
    adversarial = build_adversarial_negatives(random.Random(RANDOM_SEED))
    metrics_baseline = evaluate(base_dataset)
    metrics_baseline["scenario"] = "baseline_easy_negatives_only"
    metrics_baseline["randomization_fraction"] = 0.0
    rows.append(metrics_baseline)
    print(f"  baseline (original easy negatives only): precision={metrics_baseline['precision']} "
          f"recall={metrics_baseline['recall']} f1={metrics_baseline['f1']}")

    metrics_adversarial = evaluate(base_dataset + adversarial)
    metrics_adversarial["scenario"] = "with_adversarial_negatives"
    metrics_adversarial["randomization_fraction"] = 0.0
    rows.append(metrics_adversarial)
    print(f"  with {len(adversarial)} adversarial negatives added: "
          f"precision={metrics_adversarial['precision']} recall={metrics_adversarial['recall']} "
          f"f1={metrics_adversarial['f1']}")
    return rows


def save_csv(rows: list[dict]) -> str:
    os.makedirs(RESULTS_DIR, exist_ok=True)
    path = os.path.join(RESULTS_DIR, "wifi_classification_benchmark.csv")
    fieldnames = ["scenario", "randomization_fraction", "tp", "fp", "tn", "fn", "precision", "recall", "f1", "accuracy"]
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    return path


def save_plot(rows: list[dict]):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        return None

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.5))
    for scenario, label, marker in (
        ("mac_only", "MAC randomized only (SSID intact)", "o"),
        ("mac_and_ssid", "MAC randomized + SSID genericized", "s"),
    ):
        scen_rows = [r for r in rows if r["scenario"] == scenario]
        x = [r["randomization_fraction"] * 100 for r in scen_rows]
        ax1.plot(x, [r["f1"] for r in scen_rows], marker=marker, label=f"F1 — {label}")

    ax1.set_xlabel("Drone samples affected (%)")
    ax1.set_ylabel("F1 score")
    ax1.set_ylim(0, 1.05)
    ax1.set_title("Robustness under MAC/SSID evasion")
    ax1.legend(fontsize=8)
    ax1.grid(alpha=0.3)

    baseline = next(r for r in rows if r["scenario"] == "baseline_easy_negatives_only")
    adversarial = next(r for r in rows if r["scenario"] == "with_adversarial_negatives")
    labels = ["Original\n(easy negatives only)", "With adversarial\nnegatives added"]
    precisions = [baseline["precision"], adversarial["precision"]]
    bars = ax2.bar(labels, precisions, color=["#4C72B0", "#C44E52"])
    for bar, value in zip(bars, precisions):
        ax2.text(bar.get_x() + bar.get_width() / 2, value + 0.02, f"{value:.3f}", ha="center")
    ax2.set_ylabel("Precision")
    ax2.set_ylim(0, 1.1)
    ax2.set_title("Precision: construct-validity negatives\nvs. adversarial negatives")
    ax2.grid(alpha=0.3, axis="y")

    fig.suptitle(f"Wi-Fi drone classification benchmark "
                 f"(n={N_POSITIVE} drone + {N_NEGATIVE} non-drone samples per point)")
    fig.tight_layout()
    path = os.path.join(RESULTS_DIR, "wifi_classification_benchmark.png")
    fig.savefig(path, dpi=150)
    return path


if __name__ == "__main__":
    rows = run_benchmark()
    csv_path = save_csv(rows)
    plot_path = save_plot(rows)
    print(f"\nSaved: {csv_path}")
    if plot_path:
        print(f"Saved: {plot_path}")

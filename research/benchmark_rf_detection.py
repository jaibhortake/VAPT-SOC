"""
Benchmark: RF spectral-analysis detection rate vs. false-positive rate
across a swept signal-to-noise ratio (SNR).

This is a controlled, synthetic-signal benchmark (not a live-air field
trial — the project repository contains no field-recorded drone RF
captures with ground truth, and this environment has no HackRF hardware
attached). It exists to give the spectral-analysis module (services/
rf_spectral_analysis.py) an honest, reproducible quantitative evaluation,
in the same spirit as how a new signal-processing method is usually first
validated against synthetic signals with known ground truth before field
trials. Every number in results/rf_detection_benchmark.csv is produced by
actually running analyze_iq_samples() on generated signals in this script
— nothing here is a literature number or an invented result.

Method
------
For each SNR value in SNR_RANGE_DB:
  - TRIALS_PER_POINT "positive" captures are generated: Gaussian noise at a
    fixed power plus a duty-cycled tone at `tone_offset_hz` inside the
    2.4 GHz drone band, with tone power set to hit the target SNR.
  - TRIALS_PER_POINT "negative (pure noise)" captures are generated: the
    same noise, with no tone at all (simulating an empty-spectrum capture).
  - TRIALS_PER_POINT "negative (in-band emitter)" captures are generated:
    the same noise plus a duty-cycled, non-drone-shaped in-band signal —
    alternating per trial between a Wi-Fi-OFDM-like wideband multi-tone
    burst and a Bluetooth-like narrowband frequency-hopping tone, both
    inside the same 2.4 GHz sub-band the detector monitors, at the same
    SNR as that row's drone-tone positive. This tests whether the
    detector's drone-band PSD-peak heuristic can be tripped by an
    ordinary in-band emitter that merely shares the band — it was never
    exercised by the original pure-noise negative, which made the
    original 0% false-positive rate an artifact of an easy negative set
    rather than evidence of shape discrimination.
  - Each is run through analyze_iq_samples(); a run counts as a detection
    if drone_activity_detected is True.
  - detection_rate = true positives / TRIALS_PER_POINT (on positive captures)
  - false_positive_rate = false positives / TRIALS_PER_POINT (on pure-noise
    negative captures) — kept for continuity with the original benchmark.
  - false_positive_rate_inband_emitter = false positives / TRIALS_PER_POINT
    (on the new in-band-emitter negative captures) — the harder, honest
    FPR against a realistic non-drone in-band signal.

Run: `python research/benchmark_rf_detection.py` from backend/ (with its
venv active) — it imports services.rf_spectral_analysis directly.
"""

import csv
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))
from services.rf_spectral_analysis import analyze_iq_samples  # noqa: E402

SAMPLE_RATE_HZ = 2_000_000
CENTER_FREQ_HZ = 2_400_000_000
TONE_OFFSET_HZ = 300_000
N_SAMPLES = 100_000
TRIALS_PER_POINT = 40
# Finer resolution around the detector's transition region (found empirically
# to sit near -13..-11 dB for this capture length/threshold), coarser further out.
SNR_RANGE_DB = [-20, -18, -16, -15, -14, -13, -12, -11, -10, -9, -6, -3, 0, 6, 12, 18]
RESULTS_DIR = os.path.join(os.path.dirname(__file__), "results")


def _make_capture(snr_db: float, noise_std: float, seed: int, with_tone: bool) -> np.ndarray:
    rng = np.random.default_rng(seed)
    t = np.arange(N_SAMPLES) / SAMPLE_RATE_HZ
    noise = noise_std * (rng.normal(size=N_SAMPLES) + 1j * rng.normal(size=N_SAMPLES))
    if not with_tone:
        return noise
    noise_power = 2 * noise_std ** 2
    tone_power = noise_power * (10 ** (snr_db / 10))
    tone_amplitude = np.sqrt(tone_power)
    burst_mask = ((np.arange(N_SAMPLES) // 2000) % 3 == 0).astype(float)  # FHSS-like duty cycling
    tone = tone_amplitude * np.exp(1j * 2 * np.pi * TONE_OFFSET_HZ * t) * burst_mask
    return noise + tone


def _make_inband_emitter_capture(snr_db: float, noise_std: float, seed: int, kind: str) -> np.ndarray:
    """Harder negative: noise plus a duty-cycled, non-drone-shaped in-band
    signal, at the same per-trial SNR as the drone-tone positives.

    kind="wifi_ofdm": a wideband multi-tone burst spread across most of the
    captured bandwidth, approximating an OFDM-like occupied-bandwidth shape
    (as opposed to the drone positive's single narrowband tone).

    kind="bluetooth": a narrowband tone that hops between several
    frequencies inside the band across the capture, approximating
    Bluetooth-style frequency hopping (as opposed to the drone positive's
    fixed-frequency tone).

    Both are duty-cycled with the same burst_mask pattern used for the
    drone-tone positives, so the only difference being tested is signal
    *shape*, not burstiness.
    """
    rng = np.random.default_rng(seed)
    t = np.arange(N_SAMPLES) / SAMPLE_RATE_HZ
    noise = noise_std * (rng.normal(size=N_SAMPLES) + 1j * rng.normal(size=N_SAMPLES))
    noise_power = 2 * noise_std ** 2
    sig_power = noise_power * (10 ** (snr_db / 10))
    burst_mask = ((np.arange(N_SAMPLES) // 2000) % 3 == 0).astype(float)

    if kind == "wifi_ofdm":
        offsets_hz = np.linspace(-0.35, 0.35, 12) * SAMPLE_RATE_HZ
        amplitude_each = np.sqrt(sig_power / len(offsets_hz))
        sig = np.zeros(N_SAMPLES, dtype=complex)
        for offset_hz in offsets_hz:
            phase = rng.uniform(0, 2 * np.pi)
            sig += amplitude_each * np.exp(1j * (2 * np.pi * offset_hz * t + phase))
        sig *= burst_mask
    elif kind == "bluetooth":
        n_hops = 8
        hop_offsets_hz = rng.uniform(-0.4, 0.4, size=n_hops) * SAMPLE_RATE_HZ
        hop_len = N_SAMPLES // n_hops
        amplitude = np.sqrt(sig_power)
        sig = np.zeros(N_SAMPLES, dtype=complex)
        for h in range(n_hops):
            start, end = h * hop_len, min((h + 1) * hop_len, N_SAMPLES)
            sig[start:end] = amplitude * np.exp(1j * 2 * np.pi * hop_offsets_hz[h] * t[start:end])
        sig *= burst_mask
    else:
        raise ValueError(f"unknown in-band emitter kind: {kind}")

    return noise + sig


def run_benchmark() -> list[dict]:
    noise_std = 0.05
    rows = []
    seed = 0
    inband_kinds = ("wifi_ofdm", "bluetooth")
    for snr_db in SNR_RANGE_DB:
        tp = fp_noise = fp_inband = 0
        for trial in range(TRIALS_PER_POINT):
            seed += 1
            pos = _make_capture(snr_db, noise_std, seed, with_tone=True)
            result = analyze_iq_samples(pos, CENTER_FREQ_HZ, SAMPLE_RATE_HZ)
            if result.drone_activity_detected:
                tp += 1

            seed += 1
            neg_noise = _make_capture(snr_db, noise_std, seed, with_tone=False)
            result_neg_noise = analyze_iq_samples(neg_noise, CENTER_FREQ_HZ, SAMPLE_RATE_HZ)
            if result_neg_noise.drone_activity_detected:
                fp_noise += 1

            seed += 1
            kind = inband_kinds[trial % len(inband_kinds)]
            neg_inband = _make_inband_emitter_capture(snr_db, noise_std, seed, kind)
            result_neg_inband = analyze_iq_samples(neg_inband, CENTER_FREQ_HZ, SAMPLE_RATE_HZ)
            if result_neg_inband.drone_activity_detected:
                fp_inband += 1

        rows.append({
            "snr_db": snr_db,
            "detection_rate": tp / TRIALS_PER_POINT,
            "false_positive_rate": fp_noise / TRIALS_PER_POINT,
            "false_positive_rate_inband_emitter": fp_inband / TRIALS_PER_POINT,
            "trials": TRIALS_PER_POINT,
        })
        print(f"SNR {snr_db:+3d} dB -> detection_rate={rows[-1]['detection_rate']:.2f}  "
              f"false_positive_rate(noise)={rows[-1]['false_positive_rate']:.2f}  "
              f"false_positive_rate(in-band emitter)={rows[-1]['false_positive_rate_inband_emitter']:.2f}")
    return rows


def save_csv(rows: list[dict]) -> str:
    os.makedirs(RESULTS_DIR, exist_ok=True)
    path = os.path.join(RESULTS_DIR, "rf_detection_benchmark.csv")
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    return path


def save_plot(rows: list[dict]) -> str | None:
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib not installed; skipping plot generation")
        return None

    snr = [r["snr_db"] for r in rows]
    det = [r["detection_rate"] for r in rows]
    fpr_noise = [r["false_positive_rate"] for r in rows]
    fpr_inband = [r["false_positive_rate_inband_emitter"] for r in rows]

    fig, ax = plt.subplots(figsize=(6.5, 4.5))
    ax.plot(snr, det, marker="o", label="Detection rate (drone tone present)")
    ax.plot(snr, fpr_noise, marker="s", label="False-positive rate (pure-noise negative)")
    ax.plot(snr, fpr_inband, marker="^", label="False-positive rate (in-band emitter negative)")
    ax.set_xlabel("Signal-to-noise ratio (dB)")
    ax.set_ylabel("Rate")
    ax.set_ylim(-0.05, 1.05)
    ax.set_title("RF spectral-analysis detection performance vs. SNR\n"
                 f"({TRIALS_PER_POINT} synthetic trials per point)")
    ax.legend(fontsize=8)
    ax.grid(alpha=0.3)
    fig.tight_layout()

    path = os.path.join(RESULTS_DIR, "rf_detection_benchmark.png")
    fig.savefig(path, dpi=150)
    return path


if __name__ == "__main__":
    rows = run_benchmark()
    csv_path = save_csv(rows)
    plot_path = save_plot(rows)
    print(f"\nSaved: {csv_path}")
    if plot_path:
        print(f"Saved: {plot_path}")

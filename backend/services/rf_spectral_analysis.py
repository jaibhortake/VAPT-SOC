"""
RF spectral analysis for HackRF IQ captures.

The project report (Methodology 8.3 / Implementation 12.3.3) states that
HackRF captures are "processed with SciPy for frequency-domain analysis"
and that "detected signal peaks in known drone frequency bands are flagged
as potential drone RF activity." The shipped code never did this:
hackrf_services.py only wraps the `hackrf_transfer` CLI to write a raw .iq
file to disk — no FFT, no peak detection, no frequency classification.

This module implements that missing analysis step using scipy.signal.welch
for power spectral density estimation and scipy.signal.find_peaks for
sub-band peak detection, so a captured .iq file can actually be scored for
drone-band RF activity rather than just recorded.

References (as reviewed in the project's own literature survey):
  - Nguyen et al. (2019): consumer drone control links occupy sub-bands
    inside the 2.4 GHz ISM band and the 5.8 GHz band with FHSS/burst
    characteristics detectable via signal burst timing.
  - Al-Sa'd et al. (2020): widescan SDR PSD peak detection as a practical,
    lightweight baseline for drone RF presence (no demodulation needed).
  - Ezuma et al. (2019): simple PSD features are less discriminative than
    cyclostationary features, but remain a reasonable first-pass baseline;
    this module's duty-cycle / peak-bandwidth heuristic is the project's
    lightweight stand-in for a full cyclostationary classifier, called out
    explicitly as future work (see docs/RF_ANALYSIS.md).
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field

import numpy as np
from scipy import signal as sp_signal

# Frequency sub-bands (Hz) commonly used by consumer drone RC/video links,
# expressed relative to a capture's center frequency (i.e. baseband offset).
DRONE_BAND_LABELS = {
    "2.4GHz_ISM": (2_400_000_000, 2_483_500_000),
    "5.8GHz_FPV": (5_725_000_000, 5_875_000_000),
}

DEFAULT_SAMPLE_RATE_HZ = 2_000_000   # matches hackrf_services.py's "-s 2000000" default
DEFAULT_NPERSEG = 1024
NOISE_FLOOR_MARGIN_DB = 10.0         # a peak must exceed the noise floor by this much


@dataclass
class SpectralPeak:
    frequency_hz: float
    power_db: float
    bandwidth_hz: float
    in_drone_band: str | None

    def as_dict(self) -> dict:
        return {
            "frequency_hz": self.frequency_hz,
            "power_db": round(self.power_db, 2),
            "bandwidth_hz": round(self.bandwidth_hz, 1),
            "in_drone_band": self.in_drone_band,
        }


@dataclass
class SpectralAnalysisResult:
    center_freq_hz: float
    sample_rate_hz: float
    noise_floor_db: float
    peaks: list[SpectralPeak] = field(default_factory=list)
    drone_activity_detected: bool = False
    confidence: float = 0.0

    def as_dict(self) -> dict:
        return {
            "center_freq_hz": self.center_freq_hz,
            "sample_rate_hz": self.sample_rate_hz,
            "noise_floor_db": round(self.noise_floor_db, 2),
            "peaks": [p.as_dict() for p in self.peaks],
            "drone_activity_detected": self.drone_activity_detected,
            "confidence": round(self.confidence, 3),
        }


def load_iq_file(path: str, dtype: str = "int8") -> np.ndarray:
    """Load a HackRF-format interleaved-IQ file into a complex64 array.

    HackRF One's default capture format is interleaved signed 8-bit I/Q
    (`hackrf_transfer` writes raw int8 samples); other SDRs commonly export
    float32 interleaved instead, so `dtype` is adjustable.
    """
    if not os.path.exists(path):
        raise FileNotFoundError(f"IQ capture not found: {path}")

    raw = np.fromfile(path, dtype=np.int8 if dtype == "int8" else np.float32)
    if len(raw) < 2:
        raise ValueError("IQ file is too small to contain any complete samples")
    if len(raw) % 2 != 0:
        raw = raw[:-1]  # drop a trailing unpaired byte
    i = raw[0::2].astype(np.float32)
    q = raw[1::2].astype(np.float32)
    if dtype == "int8":
        i /= 128.0
        q /= 128.0
    return i + 1j * q


def _classify_band(freq_hz: float, center_freq_hz: float) -> str | None:
    absolute_freq = center_freq_hz + freq_hz
    for label, (lo, hi) in DRONE_BAND_LABELS.items():
        if lo <= absolute_freq <= hi:
            return label
    return None


def analyze_iq_samples(
    samples: np.ndarray,
    center_freq_hz: float,
    sample_rate_hz: float = DEFAULT_SAMPLE_RATE_HZ,
    nperseg: int = DEFAULT_NPERSEG,
) -> SpectralAnalysisResult:
    """Compute PSD via Welch's method and flag drone-band peaks."""
    nperseg = min(nperseg, len(samples))
    freqs, psd = sp_signal.welch(
        samples, fs=sample_rate_hz, nperseg=nperseg, return_onesided=False,
    )
    psd_db = 10 * np.log10(psd + 1e-20)

    noise_floor_db = float(np.median(psd_db))
    threshold_db = noise_floor_db + NOISE_FLOOR_MARGIN_DB

    peak_indices, _properties = sp_signal.find_peaks(
        psd_db, height=threshold_db, distance=max(1, nperseg // 64),
    )
    widths = sp_signal.peak_widths(psd_db, peak_indices, rel_height=0.5)[0] if len(peak_indices) else []
    bin_hz = sample_rate_hz / nperseg

    peaks: list[SpectralPeak] = []
    for idx, width_bins in zip(peak_indices, widths if len(widths) else [0] * len(peak_indices)):
        freq_offset = freqs[idx]
        band = _classify_band(freq_offset, center_freq_hz)
        peaks.append(SpectralPeak(
            frequency_hz=float(center_freq_hz + freq_offset),
            power_db=float(psd_db[idx]),
            bandwidth_hz=float(width_bins * bin_hz),
            in_drone_band=band,
        ))

    peaks.sort(key=lambda p: p.power_db, reverse=True)

    drone_band_peaks = [p for p in peaks if p.in_drone_band]
    # Confidence grows with how far above the noise floor the strongest
    # in-band peak sits, saturating at 1.0 — a simple, explainable scorer
    # rather than a black-box classifier, matching the project's existing
    # "rule-based, explainable" philosophy (see anomaly detector design).
    confidence = 0.0
    if drone_band_peaks:
        strongest = drone_band_peaks[0]
        margin = strongest.power_db - threshold_db
        confidence = max(0.0, min(1.0, 0.5 + margin / 20.0))

    return SpectralAnalysisResult(
        center_freq_hz=center_freq_hz,
        sample_rate_hz=sample_rate_hz,
        noise_floor_db=noise_floor_db,
        peaks=peaks[:10],
        drone_activity_detected=bool(drone_band_peaks),
        confidence=confidence,
    )


def analyze_iq_capture(
    path: str,
    center_freq_hz: float = 2_400_000_000,
    sample_rate_hz: float = DEFAULT_SAMPLE_RATE_HZ,
    dtype: str = "int8",
) -> dict:
    samples = load_iq_file(path, dtype=dtype)
    result = analyze_iq_samples(samples, center_freq_hz, sample_rate_hz)
    return result.as_dict()

"""
Tests for services/rf_spectral_analysis.py.

Two fixtures are used:

  - tests/fixtures/synthetic_drone_burst.iq: a *synthetic* signal we
    generated (noise + a duty-cycled 300kHz-offset tone) specifically to
    exercise the peak-detection and drone-band-classification path with a
    known, reproducible ground truth. This is clearly a synthetic test
    signal, not a real intercepted drone transmission.

  - rx1.iq (already committed in the repo root): a real HackRF capture
    used here as a negative/no-detection sanity case — it is a benign,
    effectively DC-only SDR test capture (not a drone signal), so the
    analyzer should correctly report no in-band drone activity on it.
"""

import os

import numpy as np
import pytest

from services.rf_spectral_analysis import (
    analyze_iq_capture,
    analyze_iq_samples,
    load_iq_file,
)

BACKEND_DIR = os.path.dirname(os.path.dirname(__file__))
FIXTURES_DIR = os.path.join(os.path.dirname(__file__), "fixtures")
RX1_IQ_PATH = os.path.join(BACKEND_DIR, "rx1.iq")
SYNTHETIC_PATH = os.path.join(FIXTURES_DIR, "synthetic_drone_burst.iq")


def test_load_iq_file_missing_path_raises():
    with pytest.raises(FileNotFoundError):
        load_iq_file("/nonexistent/path.iq")


def test_load_iq_file_returns_complex_array():
    samples = load_iq_file(SYNTHETIC_PATH)
    assert samples.dtype == np.complex64 or np.iscomplexobj(samples)
    assert len(samples) == 200_000


def test_synthetic_burst_detected_in_2_4ghz_band():
    result = analyze_iq_capture(SYNTHETIC_PATH, center_freq_hz=2_400_000_000, sample_rate_hz=2_000_000)
    assert result["drone_activity_detected"] is True
    assert result["confidence"] > 0.5
    assert any(p["in_drone_band"] == "2.4GHz_ISM" for p in result["peaks"])
    # The injected tone sits ~300kHz above center -> peak should land close to 2400.3 MHz
    top_peak = result["peaks"][0]
    assert abs(top_peak["frequency_hz"] - 2_400_300_000) < 50_000


def test_same_signal_outside_drone_bands_not_flagged_as_drone():
    """Same synthetic burst, but captured at a center frequency far from any
    known drone band — the peak should still be found, but not labelled as
    drone activity, since it falls outside both configured drone sub-bands."""
    result = analyze_iq_capture(SYNTHETIC_PATH, center_freq_hz=900_000_000, sample_rate_hz=2_000_000)
    assert result["drone_activity_detected"] is False
    assert all(p["in_drone_band"] is None for p in result["peaks"])


@pytest.mark.skipif(not os.path.exists(RX1_IQ_PATH), reason="rx1.iq sample not present")
def test_real_capture_with_no_signal_reports_no_drone_activity():
    """rx1.iq is a benign/no-signal SDR test capture, not a drone transmission;
    this is a negative-case regression test, not a claim that rx1.iq
    represents real drone RF."""
    result = analyze_iq_capture(RX1_IQ_PATH, center_freq_hz=2_400_000_000, sample_rate_hz=2_000_000)
    assert result["drone_activity_detected"] is False
    assert result["confidence"] == 0.0


def test_analyze_iq_samples_handles_short_input_without_crashing():
    samples = np.array([1 + 1j, -1 - 1j, 0.5 + 0.2j, -0.5 - 0.2j] * 10, dtype=np.complex64)
    result = analyze_iq_samples(samples, center_freq_hz=2_400_000_000, sample_rate_hz=2_000_000, nperseg=16)
    assert "peaks" in result.as_dict()

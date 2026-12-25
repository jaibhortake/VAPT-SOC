# RF Spectral Analysis

`backend/services/rf_spectral_analysis.py` adds the FFT/PSD-based signal
processing that the project's methodology always intended for HackRF
captures, but earlier versions of the code never implemented — the HackRF
module was a `subprocess` wrapper around `hackrf_transfer` with no analysis
step at all.

## How it works

1. `load_iq_file` reads a HackRF-format interleaved int8 I/Q capture into a
   complex NumPy array.
2. `analyze_iq_samples` estimates power spectral density with
   `scipy.signal.welch` (chosen over a single raw FFT for its lower
   variance on noisy captures), then finds local maxima with
   `scipy.signal.find_peaks` against a noise-floor-relative threshold
   (median PSD + 10 dB).
3. Each peak's absolute frequency (`center_freq + offset`) is checked
   against the 2.4 GHz ISM and 5.8 GHz FPV sub-bands used by consumer
   drone RC/video links.
4. A confidence score (0–1) is derived from how far the strongest in-band
   peak sits above the noise floor — an explainable, rule-based score in
   the same spirit as the project's existing threshold-based anomaly
   detector, not a trained classifier.

## Endpoint

`POST /analyze` — `{"file": "<path>.iq", "center_freq": <Hz>, "sample_rate": <Hz>}`
returns the full analysis (noise floor, peaks, drone-band flags,
confidence). The result is cached in-process and consumed by
`GET /fusion/status`.

## Known limitations / honest scope

- PSD peak detection is a simple-but-explainable baseline. The project's
  own literature review (Ezuma et al., 2019) notes that cyclostationary
  features (the spectral correlation function) are more discriminative
  between genuine drone FHSS bursts and other 2.4/5.8 GHz traffic
  (Wi-Fi, Bluetooth, microwave ovens) than PSD alone. Adding a
  cyclostationary feature extractor is listed as future work rather than
  implemented here, to avoid overstating what this version does.
- It analyzes a capture file after the fact; it does not yet drive HackRF
  itself to sweep and capture automatically (that remains in
  `hackrf_services.py`'s existing manual TX/RX controls).
- Band classification uses fixed sub-band boundaries, not a per-drone
  signature database — it detects "RF activity consistent with a drone
  band," not "this is a DJI Mavic."

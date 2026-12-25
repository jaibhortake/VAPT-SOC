# Multi-Sensor Fusion Engine

`backend/services/fusion_service.py` combines the three previously
disconnected detection modalities — YOLO computer vision, HackRF RF
spectral analysis, Wi-Fi SSID/OUI classification — into one operator-facing
verdict, exposed at `GET /fusion/status`.

## Design

Each modality is reduced to a `(present: bool, confidence: 0..1)` pair:

| Modality | Source | Confidence derived from |
|---|---|---|
| vision | `drone_detection_service.get_detection_stats()` | mean YOLO box confidence over recent detections |
| rf | `rf_spectral_analysis.analyze_iq_capture()` (cached from the last `/analyze` call) | in-band peak margin above the noise floor |
| wifi | `classification_service.summarize_classifications()` (cached from the last `/scan/classified` call) | highest-confidence classified network |

The fused score is a weighted average (default weights: vision 0.4, rf 0.3,
wifi 0.3) **renormalized over only the modalities currently reporting
data**, so an idle sensor (e.g. the camera not started) doesn't drag the
score down — it's simply excluded rather than counted as 0.

Thresholds: `>= 0.75` → `confirmed_drone`, `>= 0.4` → `suspected_drone`,
otherwise `no_threat`.

## Why this design, and what it is not

The project's literature review already argues for sensor fusion (Guvenc
et al. 2018; Shi et al. 2020's Bayesian posterior-update model; Nguyen et
al. 2021's measured 97%-vs-92% detection-rate improvement from fusion).
This implementation is a transparent, explainable weighted-average fusion
— not a trained Bayesian network or learned fusion model. That is a
deliberate, honestly-stated simplification: it demonstrates and validates
the *fusion architecture* (how three independently-built modalities feed
one unified verdict, with graceful degradation when a sensor is idle)
without claiming a probabilistic model we have not actually trained or
validated against labelled multi-sensor data. Replacing the fixed weights
with a learned/Bayesian combiner, once labelled fused-sensor data exists,
is listed as future work.

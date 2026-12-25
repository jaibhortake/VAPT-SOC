"""
Multi-sensor fusion engine.

VAPT-SOC runs three independent drone-detection modalities (YOLO computer
vision, HackRF RF spectral analysis, Wi-Fi SSID/OUI classification), but
before this change they only existed as three separate, unconnected
dashboard panels — nothing combined their outputs into a single verdict.

The project's own literature review cites exactly this as the real-world
best practice:
  - Guvenc et al. (2018): multi-sensor fusion substantially outperforms any
    single detection modality in both detection probability and false-alarm
    rate.
  - Shi et al. (2020): a Bayesian-style fusion model where each modality
    independently updates a posterior probability of drone presence.
  - Nguyen et al. (2021): a fused 3-sensor system (radar+vision+RF) reached
    97% detection vs. 92% for the best single sensor, while cutting false
    alarms 60%.

This module is DroneVault/VAPT-SOC's implementation of that idea: each
modality is reduced to a 0-1 "drone probability" signal, combined with
configurable per-modality weights (renormalized over whichever modalities
currently have data — a sensor that hasn't reported anything simply isn't
counted, rather than silently pulling the fused score toward zero), and
thresholded into an operator-facing verdict. This is an explicit weighted
average rather than a trained Bayesian network, which is an honest
simplification documented as future work (see docs/FUSION_ENGINE.md) —
the point of this version is to demonstrate and validate the fusion
*architecture*, not to claim a learned probabilistic model.
"""

from __future__ import annotations

from dataclasses import dataclass, field

DEFAULT_WEIGHTS = {
    "vision": 0.4,   # YOLO computer-vision detections (generally most direct evidence)
    "rf": 0.3,       # HackRF spectral peak confidence
    "wifi": 0.3,     # Wi-Fi SSID/OUI/RSSI classification confidence
}

CONFIRMED_THRESHOLD = 0.75
SUSPECTED_THRESHOLD = 0.4


@dataclass
class ModalitySignal:
    name: str
    present: bool
    confidence: float = 0.0
    detail: dict | None = None


@dataclass
class FusionResult:
    fused_confidence: float
    verdict: str  # "confirmed_drone" | "suspected_drone" | "no_threat"
    modalities: list[ModalitySignal] = field(default_factory=list)

    def as_dict(self) -> dict:
        return {
            "fused_confidence": round(self.fused_confidence, 3),
            "verdict": self.verdict,
            "modalities": [
                {
                    "name": m.name,
                    "present": m.present,
                    "confidence": round(m.confidence, 3),
                    "detail": m.detail,
                }
                for m in self.modalities
            ],
        }


def _vision_signal(detection_stats: dict | None) -> ModalitySignal:
    if not detection_stats or not detection_stats.get("total"):
        return ModalitySignal(name="vision", present=False)
    return ModalitySignal(
        name="vision",
        present=True,
        confidence=float(detection_stats.get("avg_confidence", 0.0)),
        detail={
            "total_detections": detection_stats.get("total"),
            "latest": detection_stats.get("latest_detection"),
        },
    )


def _rf_signal(rf_result: dict | None) -> ModalitySignal:
    if not rf_result:
        return ModalitySignal(name="rf", present=False)
    return ModalitySignal(
        name="rf",
        present=True,
        confidence=float(rf_result.get("confidence", 0.0)),
        detail={
            "drone_activity_detected": rf_result.get("drone_activity_detected"),
            "top_peak": (rf_result.get("peaks") or [None])[0],
        },
    )


def _wifi_signal(classification_summary: dict | None) -> ModalitySignal:
    if not classification_summary or not classification_summary.get("total_scanned"):
        return ModalitySignal(name="wifi", present=False)
    return ModalitySignal(
        name="wifi",
        present=True,
        confidence=float(classification_summary.get("highest_confidence", 0.0)),
        detail={
            "counts": classification_summary.get("counts"),
            "highest_confidence_network": classification_summary.get("highest_confidence_network"),
        },
    )


def fuse_detections(
    detection_stats: dict | None = None,
    rf_result: dict | None = None,
    wifi_classification_summary: dict | None = None,
    weights: dict | None = None,
) -> dict:
    """Combine the three modalities' latest results into one fused verdict.

    Any modality that has not reported data (e.g. the camera isn't running,
    or no HackRF capture has been analyzed yet) is excluded from the fusion
    rather than treated as "confidence 0" — this avoids an idle sensor
    dragging the fused score down just because it hasn't been used.
    """
    weights = weights or DEFAULT_WEIGHTS
    modalities = [
        _vision_signal(detection_stats),
        _rf_signal(rf_result),
        _wifi_signal(wifi_classification_summary),
    ]

    present = [m for m in modalities if m.present]
    if not present:
        return FusionResult(fused_confidence=0.0, verdict="no_threat", modalities=modalities).as_dict()

    total_weight = sum(weights.get(m.name, 0.0) for m in present) or 1.0
    fused = sum(weights.get(m.name, 0.0) * m.confidence for m in present) / total_weight

    if fused >= CONFIRMED_THRESHOLD:
        verdict = "confirmed_drone"
    elif fused >= SUSPECTED_THRESHOLD:
        verdict = "suspected_drone"
    else:
        verdict = "no_threat"

    return FusionResult(fused_confidence=fused, verdict=verdict, modalities=modalities).as_dict()

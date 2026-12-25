"""
Wi-Fi drone classification engine.

The project report (Methodology 8.3 / Module 6) describes a classification
engine that combines SSID pattern matching, MAC OUI lookup and RSSI into a
confidence-weighted "Known Drone / Suspected Drone / Unknown" verdict.
That description was never implemented in code: wifi_services.py only
scans networks, and utils/mac_lookup.py only does a bare OUI string lookup
with no SSID matching, no scoring and no classification labels at all.

This module implements the engine the report describes, so the scanner's
output can finally carry a classification instead of raw SSID/BSSID rows.

SSID patterns are drawn from the manufacturer naming conventions documented
in the public literature reviewed in the project report (Birnbach et al.,
NDSS 2017, for DJI's SSID scheme; Sciancalepore et al., 2020, on keeping an
up-to-date drone SSID/OUI database). OUI prefixes reuse the existing
latest_oui_lookup.json already shipped in the repo.
"""

import re
import time
from dataclasses import dataclass, field

from utils.mac_lookup import lookup_vendor

# In-memory store of recently classified drone BSSIDs, keyed by BSSID
# (upper-cased). Populated every time classify_networks() runs (i.e. every
# /scan/classified call) so that other routes — notably /deauth's safety
# check in wifi_routes.py — can confirm server-side that a BSSID was
# actually seen as a known/suspected drone recently, rather than trusting
# a label the client sends in the request body.
CLASSIFIED_TARGET_FRESHNESS_SECONDS = 10 * 60  # 10 minutes

_classified_targets: dict[str, dict] = {}


def record_classified_targets(classified_networks: list[dict]) -> None:
    """Record the BSSID + timestamp of every known_drone/suspected_drone
    result in a classify_networks() batch."""
    now = time.time()
    for net in classified_networks:
        classification = net.get("drone_classification", {})
        label = classification.get("classification")
        bssid = net.get("BSSID")
        if bssid and label in ("known_drone", "suspected_drone"):
            _classified_targets[bssid.upper()] = {"label": label, "classified_at": now}


def get_confirmed_classification(bssid: str) -> dict | None:
    """Return {"label": ..., "classified_at": ...} for bssid if it was
    classified as known_drone/suspected_drone within the freshness window,
    else None (never classified, classified as unknown, or stale)."""
    if not bssid:
        return None
    entry = _classified_targets.get(bssid.upper())
    if not entry:
        return None
    if time.time() - entry["classified_at"] > CLASSIFIED_TARGET_FRESHNESS_SECONDS:
        return None
    return entry

# (regex, manufacturer, base_confidence) — checked in order, first match wins.
SSID_PATTERNS: list[tuple[re.Pattern, str, float]] = [
    (re.compile(r"^MAVIC[-_]", re.IGNORECASE), "DJI", 0.9),
    (re.compile(r"^DJI[-_]", re.IGNORECASE), "DJI", 0.9),
    (re.compile(r"^PHANTOM[-_]", re.IGNORECASE), "DJI", 0.9),
    (re.compile(r"^TELLO[-_]", re.IGNORECASE), "DJI (Ryze)", 0.85),
    (re.compile(r"^Parrot[-_]?(ANAFI|Bebop|Disco)?", re.IGNORECASE), "Parrot", 0.85),
    (re.compile(r"^ANAFI[-_]", re.IGNORECASE), "Parrot", 0.85),
    (re.compile(r"^Skydio[-_]", re.IGNORECASE), "Skydio", 0.85),
    (re.compile(r"^AUTEL[-_]", re.IGNORECASE), "Autel Robotics", 0.85),
    (re.compile(r"^EVO[-_]", re.IGNORECASE), "Autel Robotics", 0.7),
    (re.compile(r"^Yuneec[-_]", re.IGNORECASE), "Yuneec", 0.8),
]

# Known drone-manufacturer OUI vendor strings (from latest_oui_lookup.json),
# matched case-insensitively as a substring of the vendor name.
OUI_VENDOR_MARKERS = (
    "DJI", "DA-JIANG", "SZ DJI", "PARROT", "AUTEL", "SKYDIO", "YUNEEC",
)

RSSI_STRONG_DBM = -55   # a strong signal nudges confidence up (close proximity)
RSSI_WEAK_DBM = -85     # a very weak signal nudges confidence down (likely noise/false match)


@dataclass
class ClassificationResult:
    classification: str            # "known_drone" | "suspected_drone" | "unknown"
    confidence: float               # 0.0 - 1.0
    manufacturer: str | None
    matched_rule: str
    reasons: list[str] = field(default_factory=list)

    def as_dict(self) -> dict:
        return {
            "classification": self.classification,
            "confidence": round(self.confidence, 3),
            "manufacturer": self.manufacturer,
            "matched_rule": self.matched_rule,
            "reasons": self.reasons,
        }


def _ssid_match(ssid: str) -> tuple[str | None, float, str]:
    for pattern, manufacturer, conf in SSID_PATTERNS:
        if pattern.search(ssid or ""):
            return manufacturer, conf, f"ssid:{pattern.pattern}"
    return None, 0.0, ""


def _oui_match(bssid: str) -> tuple[str | None, float]:
    vendor = lookup_vendor(bssid or "")
    if vendor and vendor != "Vendor not found":
        upper = vendor.upper()
        if any(marker in upper for marker in OUI_VENDOR_MARKERS):
            return vendor, 0.6
    return None, 0.0


def _rssi_adjustment(signal) -> float:
    """Return a small confidence nudge (-0.1 .. +0.1) based on signal strength.

    Accepts either a raw dBm value (negative, e.g. -62) or a 0-100 "percent"
    style value some scanners (netsh on Windows) report — both are produced
    by scan_wifi() depending on platform, so this normalizes either input.
    """
    try:
        value = float(signal)
    except (TypeError, ValueError):
        return 0.0
    if value > 0:  # 0-100 percent scale -> approximate dBm
        value = -100 + value * 0.5
    if value >= RSSI_STRONG_DBM:
        return 0.1
    if value <= RSSI_WEAK_DBM:
        return -0.1
    return 0.0


def classify_network(network: dict) -> dict:
    """Classify one scanned network dict (as produced by wifi_services.scan_wifi):
    {"SSID":..., "BSSID":..., "SIGNAL":...} -> classification dict."""
    ssid = network.get("SSID", "") or ""
    bssid = network.get("BSSID", "") or ""
    signal = network.get("SIGNAL")

    ssid_vendor, ssid_conf, ssid_rule = _ssid_match(ssid)
    oui_vendor, oui_conf = _oui_match(bssid)
    rssi_adj = _rssi_adjustment(signal)

    reasons = []
    manufacturer = None
    matched_rule = "none"
    base_conf = 0.0

    if ssid_vendor and oui_vendor:
        # Both signals agree (or at least both fired) -> highest confidence.
        base_conf = min(1.0, ssid_conf + 0.15)
        manufacturer = ssid_vendor
        matched_rule = f"{ssid_rule}+oui"
        reasons = [f"SSID matches {ssid_vendor} naming convention", f"OUI vendor '{oui_vendor}' is a known drone manufacturer"]
    elif ssid_vendor:
        base_conf = ssid_conf
        manufacturer = ssid_vendor
        matched_rule = ssid_rule
        reasons = [f"SSID matches {ssid_vendor} naming convention"]
    elif oui_vendor:
        base_conf = oui_conf
        manufacturer = oui_vendor
        matched_rule = "oui"
        reasons = [f"OUI vendor '{oui_vendor}' is a known drone manufacturer"]

    confidence = max(0.0, min(1.0, base_conf + rssi_adj)) if base_conf else 0.0
    if rssi_adj and base_conf:
        reasons.append(f"signal strength adjustment {rssi_adj:+.2f}")

    if confidence >= 0.75:
        classification = "known_drone"
    elif confidence >= 0.4:
        classification = "suspected_drone"
    else:
        classification = "unknown"
        reasons = reasons or ["No SSID or OUI match against known drone signatures"]

    return ClassificationResult(
        classification=classification,
        confidence=confidence,
        manufacturer=manufacturer,
        matched_rule=matched_rule or "none",
        reasons=reasons,
    ).as_dict()


def classify_networks(networks: list[dict]) -> list[dict]:
    """Classify a batch of scanned networks, returning each original network
    dict augmented with a 'drone_classification' key."""
    results = []
    for net in networks:
        classification = classify_network(net)
        results.append({**net, "drone_classification": classification})
    record_classified_targets(results)
    return results


def summarize_classifications(classified_networks: list[dict]) -> dict:
    """Roll a classified-networks list up into counts, for dashboards."""
    counts = {"known_drone": 0, "suspected_drone": 0, "unknown": 0}
    top_confidence = 0.0
    top_network = None
    for net in classified_networks:
        c = net.get("drone_classification", {})
        label = c.get("classification", "unknown")
        counts[label] = counts.get(label, 0) + 1
        if c.get("confidence", 0) > top_confidence:
            top_confidence = c["confidence"]
            top_network = net
    return {
        "counts": counts,
        "total_scanned": len(classified_networks),
        "highest_confidence_network": top_network,
        "highest_confidence": round(top_confidence, 3),
    }

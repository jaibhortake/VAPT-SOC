from services.classification_service import (
    classify_network,
    classify_networks,
    summarize_classifications,
)

# Real OUI prefixes present in the repo's own latest_oui_lookup.json
DJI_OUI = "48:1C:B9"       # SZ DJI TECHNOLOGY CO.,LTD
PARROT_OUI = "90:03:B7"    # PARROT SA
UNKNOWN_OUI = "AA:BB:CC"


def test_ssid_and_oui_agreement_yields_known_drone():
    net = {"SSID": "Mavic-3-ABCD", "BSSID": f"{DJI_OUI}:11:22:33", "SIGNAL": -50}
    result = classify_network(net)
    assert result["classification"] == "known_drone"
    assert result["manufacturer"] == "DJI"
    assert result["confidence"] >= 0.75


def test_ssid_only_match_is_at_least_suspected():
    net = {"SSID": "ANAFI-1234", "BSSID": "11:22:33:44:55:66", "SIGNAL": -70}
    result = classify_network(net)
    assert result["classification"] in {"suspected_drone", "known_drone"}
    assert result["manufacturer"] == "Parrot"


def test_oui_only_match_without_ssid_pattern():
    net = {"SSID": "HomeWifi_5G", "BSSID": f"{PARROT_OUI}:00:00:00", "SIGNAL": -60}
    result = classify_network(net)
    assert result["manufacturer"] is not None
    assert "PARROT" in result["manufacturer"].upper()
    assert result["classification"] != "unknown"


def test_no_match_is_unknown():
    net = {"SSID": "Netgear123", "BSSID": f"{UNKNOWN_OUI}:00:00:00", "SIGNAL": -60}
    result = classify_network(net)
    assert result["classification"] == "unknown"
    assert result["confidence"] == 0.0


def test_weak_signal_reduces_confidence():
    strong = classify_network({"SSID": "DJI-Mini-99", "BSSID": "11:22:33:44:55:66", "SIGNAL": -50})
    weak = classify_network({"SSID": "DJI-Mini-99", "BSSID": "11:22:33:44:55:66", "SIGNAL": -90})
    assert weak["confidence"] < strong["confidence"]


def test_classify_networks_augments_each_entry_and_summary_counts_match():
    networks = [
        {"SSID": "Mavic-Air-2", "BSSID": f"{DJI_OUI}:11:22:33", "SIGNAL": -45},
        {"SSID": "HomeWifi", "BSSID": f"{UNKNOWN_OUI}:00:00:00", "SIGNAL": -60},
        {"SSID": "TELLO-A1B2", "BSSID": "11:22:33:44:55:66", "SIGNAL": -55},
    ]
    classified = classify_networks(networks)
    assert all("drone_classification" in n for n in classified)
    summary = summarize_classifications(classified)
    assert summary["total_scanned"] == 3
    assert summary["counts"]["known_drone"] >= 1
    assert summary["counts"]["unknown"] == 1
    assert summary["highest_confidence_network"]["SSID"] == "Mavic-Air-2"

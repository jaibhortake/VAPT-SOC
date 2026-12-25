from services.fusion_service import fuse_detections


def test_no_modalities_present_gives_no_threat():
    result = fuse_detections()
    assert result["verdict"] == "no_threat"
    assert result["fused_confidence"] == 0.0
    assert all(not m["present"] for m in result["modalities"])


def test_single_strong_modality_can_confirm_on_its_own():
    # Only vision present, high confidence -> should be able to reach confirmed
    result = fuse_detections(detection_stats={"total": 20, "avg_confidence": 0.95, "latest_detection": {}})
    assert result["verdict"] == "confirmed_drone"
    assert result["modalities"][0]["present"] is True
    assert result["modalities"][1]["present"] is False  # rf
    assert result["modalities"][2]["present"] is False  # wifi


def test_three_weak_modalities_average_to_suspected_or_lower():
    result = fuse_detections(
        detection_stats={"total": 2, "avg_confidence": 0.5, "latest_detection": {}},
        rf_result={"confidence": 0.5, "drone_activity_detected": True, "peaks": [{"frequency_hz": 2.41e9}]},
        wifi_classification_summary={"total_scanned": 1, "highest_confidence": 0.5, "counts": {}, "highest_confidence_network": {}},
    )
    assert result["fused_confidence"] == 0.5
    assert result["verdict"] == "suspected_drone"


def test_all_three_modalities_strongly_agreeing_confirms():
    result = fuse_detections(
        detection_stats={"total": 20, "avg_confidence": 0.9, "latest_detection": {}},
        rf_result={"confidence": 0.85, "drone_activity_detected": True, "peaks": [{"frequency_hz": 2.41e9}]},
        wifi_classification_summary={"total_scanned": 1, "highest_confidence": 0.9, "counts": {}, "highest_confidence_network": {}},
    )
    assert result["verdict"] == "confirmed_drone"
    assert result["fused_confidence"] > 0.85


def test_idle_sensor_does_not_drag_down_fused_score():
    """Only RF reporting, at high confidence -> fused score should equal the
    RF confidence itself (weights renormalized over present modalities),
    not be diluted by the two idle sensors."""
    result = fuse_detections(rf_result={"confidence": 0.8, "drone_activity_detected": True, "peaks": [{}]})
    assert result["fused_confidence"] == 0.8

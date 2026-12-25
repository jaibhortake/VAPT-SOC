from flask import Blueprint, jsonify

from routes.hackrf_routes import get_latest_rf_result
from routes.wifi_routes import get_latest_classification_summary
from services.drone_detection_service import get_detection_stats
from services.fusion_service import fuse_detections

fusion_bp = Blueprint('fusion', __name__)


@fusion_bp.route('/fusion/status', methods=['GET'])
def fusion_status():
    """Unified multi-sensor threat status: combines the latest YOLO
    detection stats, HackRF spectral analysis result, and Wi-Fi
    classification summary into one fused verdict (services/fusion_service.py).

    Any modality that hasn't produced data yet (camera not started, no
    /hackrf/analyze call made, no /scan/classified call made) is simply
    left out of the fusion rather than dragging the score toward zero.
    """
    result = fuse_detections(
        detection_stats=get_detection_stats(),
        rf_result=get_latest_rf_result(),
        wifi_classification_summary=get_latest_classification_summary(),
    )
    return jsonify(result)

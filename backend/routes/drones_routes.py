from flask import Blueprint, jsonify, request, send_file, Response

from services.drone_services import (
    save_upload,
    drone_parse as svc_parse,
    drone_analyze as svc_analyze,
    drone_telemetry as svc_telemetry,
)
from services.drone_detection_service import (
    start_drone_detection,
    stop_drone_detection,
    get_drone_detection_status,
    get_latest_frame,
    get_detections,
    get_detection_stats,
)
from utils.file_utils import (
    PARSE_OUTPUT_DIR,
    ANALYZE_OUTPUT_DIR,
    PATH_ANALYZE_OUTPUT_DIR,
    TELEMETRY_OUTPUT_DIR,
)
import os


drones_bp = Blueprint('drones', __name__)


@drones_bp.route('/drone/upload', methods=['POST'])
def drone_upload():
    file = request.files['file']
    filepath = save_upload(file)
    return jsonify({'status': 'uploaded', 'path': filepath})


@drones_bp.route('/drone/parse', methods=['POST'])
def drone_parse():
    filepath = request.json['path']
    outpath, err = svc_parse(filepath)
    if err:
        return jsonify({'error': err}), 500
    return jsonify({'status': 'parsed', 'output': outpath})


@drones_bp.route('/drone/analyze', methods=['POST'])
def drone_analyze():
    filepath = request.json['path']
    outpath, err = svc_analyze(filepath)
    if err:
        return jsonify({'error': err}), 500
    return jsonify({'status': 'analyzed', 'report': outpath})


@drones_bp.route('/drone/telemetry', methods=['POST'])
def drone_telemetry():
    filepath = request.json['path']
    mode = request.json.get('mode', 'flight_map')
    indicator_name = request.json.get('indicator_name')
    outpath, err = svc_telemetry(filepath, mode, indicator_name)
    if err:
        return jsonify({'error': err}), 400
        
    status_str = 'flight_map_generated' if mode == 'flight_map' else 'visualization_generated'
    return jsonify({'status': status_str, 'output': outpath})


@drones_bp.route('/drone/detect/start', methods=['POST'])
def drone_detect_start():
    try:
        data = request.json or {}
        confidence = data.get('confidence', 0.35)
        source_index = data.get('source_index', 0)
        result = start_drone_detection(confidence=confidence, source_index=source_index)
        status_code = 200 if result.get('status') == 'success' else 400
        return jsonify(result), status_code
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500


@drones_bp.route('/drone/detect/stop', methods=['POST'])
def drone_detect_stop():
    try:
        result = stop_drone_detection()
        status_code = 200 if result.get('status') in {'success', 'stopping', 'idle'} else 400
        return jsonify(result), status_code
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500


@drones_bp.route('/drone/detect/status', methods=['GET'])
def drone_detect_status():
    try:
        status = get_drone_detection_status()
        return jsonify(status)
    except Exception as e:
        import traceback
        print(f"Error in drone_detect_status: {e}")
        print(traceback.format_exc())
        return jsonify({'state': 'error', 'last_error': str(e), 'running': False}), 500


@drones_bp.route('/drone/detect/stream', methods=['GET'])
def drone_detect_stream():
    """MJPEG streaming endpoint for video feed."""
    def generate():
        while True:
            frame = get_latest_frame()
            if frame:
                yield (b'--frame\r\n'
                       b'Content-Type: image/jpeg\r\n\r\n' + frame + b'\r\n')
            else:
                # Send a placeholder frame if no frame available
                yield (b'--frame\r\n'
                       b'Content-Type: image/jpeg\r\n\r\n' + b'\r\n')
            import time
            time.sleep(0.033)  # ~30 FPS
    
    return Response(generate(), mimetype='multipart/x-mixed-replace; boundary=frame')


@drones_bp.route('/drone/detect/list', methods=['GET'])
def drone_detect_list():
    """Get list of detected drones with specifications."""
    try:
        limit = request.args.get('limit', 50, type=int)
        detections = get_detections(limit=limit)
        return jsonify({'detections': detections, 'count': len(detections)})
    except Exception as e:
        return jsonify({'error': str(e), 'detections': [], 'count': 0}), 500


@drones_bp.route('/drone/detect/stats', methods=['GET'])
def drone_detect_stats():
    """Get detection statistics."""
    try:
        return jsonify(get_detection_stats())
    except Exception as e:
        return jsonify({'error': str(e), 'total': 0, 'unique_frames': 0, 'avg_confidence': 0.0, 'latest_detection': None}), 500


@drones_bp.route('/drone/parse/history', methods=['GET'])
def drone_parse_history():
    files = sorted(os.listdir(PARSE_OUTPUT_DIR), reverse=True)
    return jsonify({'files': files})


@drones_bp.route('/drone/analyze/history', methods=['GET'])
def drone_analyze_history():
    files = sorted(os.listdir(ANALYZE_OUTPUT_DIR), reverse=True)
    return jsonify({'files': files})


@drones_bp.route('/drone/path_analysis/history', methods=['GET'])
def drone_path_analysis_history():
    files = sorted(os.listdir(PATH_ANALYZE_OUTPUT_DIR), reverse=True)
    return jsonify({'files': files})


@drones_bp.route('/drone/telemetry_visualization/history', methods=['GET'])
def drone_telemetry_visualization_history():
    files = sorted(os.listdir(TELEMETRY_OUTPUT_DIR), reverse=True)
    return jsonify({'files': files})


@drones_bp.route('/drone/parse/output/<filename>', methods=['GET'])
def get_parse_output(filename):
    return send_file(os.path.join(PARSE_OUTPUT_DIR, filename))


@drones_bp.route('/drone/analyze/output/<filename>', methods=['GET'])
def get_analyze_output(filename):
    return send_file(os.path.join(ANALYZE_OUTPUT_DIR, filename))


@drones_bp.route('/drone/path_analysis/output/<filename>', methods=['GET'])
def get_path_analysis_output(filename):
    return send_file(os.path.join(PATH_ANALYZE_OUTPUT_DIR, filename))


@drones_bp.route('/drone/telemetry_visualization/output/<filename>', methods=['GET'])
def get_telemetry_visualization_output(filename):
    return send_file(os.path.join(TELEMETRY_OUTPUT_DIR, filename))



from flask import Blueprint, jsonify, request

from services.hackrf_services import (
    hackrf_transmit_audio,
    list_hackrf_devices,
    start_rx,
    start_tx,
    stop_rx,
    stop_tx,
)
from services.rf_spectral_analysis import analyze_iq_capture

hackrf_bp = Blueprint('hackrf', __name__)

# Cached so the fusion endpoint can read the most recent RF analysis result.
_latest_rf_result = None


@hackrf_bp.route('/analyze', methods=['POST'])
def analyze_capture():
    """Run FFT/PSD-based spectral analysis (services/rf_spectral_analysis.py)
    on a previously-captured .iq file and flag any drone-band peaks found.

    Body: {"file": "<path to .iq file>", "center_freq": <Hz>, "sample_rate": <Hz>}
    `center_freq`/`sample_rate` default to the values hackrf_services.py's
    start_rx() itself defaults to (2.4 GHz / 2 Msps) when not supplied.
    """
    global _latest_rf_result
    data = request.json or {}
    file_path = data.get('file')
    if not file_path:
        return jsonify({'status': 'error', 'message': 'file path required'}), 400
    center_freq = float(data.get('center_freq', 2_400_000_000))
    sample_rate = float(data.get('sample_rate', 2_000_000))
    try:
        result = analyze_iq_capture(file_path, center_freq_hz=center_freq, sample_rate_hz=sample_rate)
    except FileNotFoundError as e:
        return jsonify({'status': 'error', 'message': str(e)}), 404
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500
    _latest_rf_result = result
    return jsonify({'status': 'success', 'analysis': result})


def get_latest_rf_result():
    """Used by fusion_routes.py; None until /analyze has been called at
    least once in this process."""
    return _latest_rf_result


@hackrf_bp.route('/devices', methods=['GET'])
def get_devices():
    devices = list_hackrf_devices()
    return jsonify({'devices': devices})


@hackrf_bp.route('/tx/start', methods=['POST'])
def tx_start():
    data = request.json
    required = ['serial', 'freq', 'rate', 'gain', 'file']
    for key in required:
        if key not in data:
            return jsonify({'status': 'error', 'message': f'Missing key: {key}'}), 400
    return jsonify(start_tx(data['serial'], data['freq'], data['rate'], data['gain'], data['file']))


@hackrf_bp.route('/tx/stop', methods=['POST'])
def tx_stop():
    data = request.json
    return jsonify(stop_tx(data['serial']))


@hackrf_bp.route('/rx/start', methods=['POST'])
def rx_start():
    data = request.json
    return jsonify(start_rx(data['serial'], data['freq'], data['rate'], data['gain'], data['file']))


@hackrf_bp.route('/rx/stop', methods=['POST'])
def rx_stop():
    data = request.json
    return jsonify(stop_rx(data['serial']))


@hackrf_bp.route('/hackrf-transmit-audio', methods=['POST'])
def hackrf_transmit_audio_route():
    data = request.json
    serial = data.get('serial')
    frequency = data.get('frequency', 1800e6)
    if not serial:
        return jsonify({'status': 'error', 'message': 'Serial required'}), 400
    return jsonify(hackrf_transmit_audio(serial, frequency))



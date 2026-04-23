from flask import Blueprint, jsonify, request

from services.hackrf_services import (
    list_hackrf_devices,
    start_tx,
    stop_tx,
    start_rx,
    stop_rx,
    hackrf_transmit_audio,
)


hackrf_bp = Blueprint('hackrf', __name__)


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



from flask import Blueprint, jsonify, request

from services.wifi_services import (
    get_latest_networks,
    start_scan_thread,
    enable_monitor_mode,
    disable_monitor_mode,
    run_deauth_attack,
    stop_deauth_attack,
    crack_wifi_handshake,
    deauth_output_buffer,
)
from utils.mac_lookup import lookup_vendor


wifi_bp = Blueprint('wifi', __name__)


@wifi_bp.route('/scan', methods=['GET'])
def scan():
    return jsonify(get_latest_networks())


@wifi_bp.route('/monitor/enable', methods=['POST'])
def monitor_enable():
    res = enable_monitor_mode()
    status = 200 if res.get('status') == 'success' else 500
    return jsonify(res), status


@wifi_bp.route('/monitor/disable', methods=['POST'])
def monitor_disable():
    res = disable_monitor_mode()
    status = 200 if res.get('status') == 'success' else 500
    return jsonify(res), status


@wifi_bp.route('/deauth', methods=['POST'])
def deauth():
    data = request.json
    bssid = data.get('bssid')
    channel = data.get('channel')
    if not bssid or not channel:
        return jsonify({'status': 'error', 'message': 'BSSID and channel required'}), 400
    return jsonify(run_deauth_attack(bssid, channel))


@wifi_bp.route('/deauth/stop', methods=['POST'])
def deauth_stop():
    return jsonify(stop_deauth_attack())


@wifi_bp.route('/mac-vendor', methods=['POST', 'OPTIONS'])
def mac_vendor():
    if request.method == 'OPTIONS':
        response = jsonify({})
        response.headers.add('Access-Control-Allow-Origin', '*')
        response.headers.add('Access-Control-Allow-Headers', 'Content-Type')
        response.headers.add('Access-Control-Allow-Methods', 'POST, OPTIONS')
        return response, 200
    data = request.json
    mac_key = data.get('mac')
    if not mac_key:
        return jsonify({'error': 'No MAC key provided'}), 400
    vendor = lookup_vendor(mac_key)
    response = jsonify({'mac': mac_key.upper().replace(':', '-')[:8], 'vendor': vendor})
    response.headers.add('Access-Control-Allow-Origin', '*')
    return response


@wifi_bp.route('/crack-wifi', methods=['POST'])
def crack_wifi():
    data = request.json
    bssid = data.get('bssid')
    channel = data.get('channel')
    essid = data.get('essid')
    interface = data.get('interface', 'wlx6083e7ede3ca')
    if not bssid or not channel:
        return jsonify({'status': 'error', 'message': 'BSSID and channel required'}), 400
    return jsonify(crack_wifi_handshake(bssid, channel, essid, interface))


@wifi_bp.route('/deauth/output', methods=['GET'])
def deauth_output():
    return jsonify({'output': ''.join(deauth_output_buffer)})



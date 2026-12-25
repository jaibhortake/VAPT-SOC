from flask import Blueprint, jsonify, request

from services.classification_service import (
    classify_networks,
    get_confirmed_classification,
    summarize_classifications,
)
from services.wifi_services import (
    crack_wifi_handshake,
    deauth_output_buffer,
    disable_monitor_mode,
    enable_monitor_mode,
    get_latest_networks,
    run_deauth_attack,
    stop_deauth_attack,
)
from utils.mac_lookup import lookup_vendor

wifi_bp = Blueprint('wifi', __name__)

# Cap the number of deauth frames sent per request instead of letting
# run_deauth_attack default to an unbounded (count=0, i.e. continuous)
# aireplay-ng run.
DEAUTH_FRAME_COUNT = 64

# Cached so other modules (the fusion endpoint) can read the most recent
# classification summary without re-scanning or re-classifying.
_latest_classification_summary = {"total_scanned": 0, "counts": {}, "highest_confidence": 0.0, "highest_confidence_network": None}


@wifi_bp.route('/scan', methods=['GET'])
def scan():
    return jsonify(get_latest_networks())


@wifi_bp.route('/scan/classified', methods=['GET'])
def scan_classified():
    """Same scan results as /scan, but each network is additionally run
    through the SSID/OUI/RSSI drone-classification engine (services/
    classification_service.py), plus a rolled-up summary for the dashboard.
    """
    global _latest_classification_summary
    networks = get_latest_networks()
    if isinstance(networks, dict) and "error" in networks:
        return jsonify(networks), 500
    classified = classify_networks(networks)
    summary = summarize_classifications(classified)
    _latest_classification_summary = summary
    return jsonify({"networks": classified, "summary": summary})


def get_latest_classification_summary() -> dict:
    """Used by fusion_routes.py; returns the summary from the last call to
    /scan/classified (empty/zeroed if that endpoint has never been hit)."""
    return _latest_classification_summary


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
    """Launch a bounded deauth attack against bssid/channel.

    Safety rails (so the README's "targeted deauthentication against
    confirmed rogue drones" claim is actually enforced server-side):
      - the client must explicitly confirm the action ("confirmed": true),
      - the BSSID must currently be a fresh known_drone/suspected_drone
        result from /scan/classified (see classification_service's
        classified-targets store) — an attacker (or a careless client)
        can't just deauth an arbitrary/unclassified BSSID,
      - the underlying aireplay-ng run is bounded (DEAUTH_FRAME_COUNT
        frames) instead of unbounded/continuous.
    """
    data = request.json or {}
    bssid = data.get('bssid')
    channel = data.get('channel')
    if not bssid or not channel:
        return jsonify({'status': 'error', 'message': 'BSSID and channel required'}), 400
    if not data.get('confirmed'):
        return jsonify({
            'status': 'error',
            'message': 'Deauth requires explicit confirmation: include "confirmed": true in the request body',
        }), 400
    if not get_confirmed_classification(bssid):
        return jsonify({
            'status': 'error',
            'message': (
                f'BSSID {bssid} is not a currently confirmed drone (known_drone/suspected_drone) '
                'from a recent /scan/classified scan. Run a classified scan to confirm this target first.'
            ),
        }), 403
    return jsonify(run_deauth_attack(bssid, channel, count=DEAUTH_FRAME_COUNT))


@wifi_bp.route('/deauth/stop', methods=['POST'])
def deauth_stop():
    return jsonify(stop_deauth_attack())


@wifi_bp.route('/mac-vendor', methods=['POST'])
def mac_vendor():
    # CORS (including the OPTIONS preflight) is handled app-wide by
    # flask-cors (see run.py's CORS(app, origins=...)) using the
    # configured frontend origin allowlist. This route used to add its
    # own Access-Control-Allow-Origin: '*' header, which bypassed that
    # allowlist for this one endpoint; removed so every route is subject
    # to the same origin restriction.
    data = request.json
    mac_key = data.get('mac')
    if not mac_key:
        return jsonify({'error': 'No MAC key provided'}), 400
    vendor = lookup_vendor(mac_key)
    return jsonify({'mac': mac_key.upper().replace(':', '-')[:8], 'vendor': vendor})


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



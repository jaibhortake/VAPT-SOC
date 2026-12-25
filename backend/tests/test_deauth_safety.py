import time

import flask
import pytest

from routes.wifi_routes import wifi_bp
from services import classification_service

KNOWN_DRONE_BSSID = "48:1C:B9:11:22:33"


@pytest.fixture
def client():
    app = flask.Flask(__name__)
    app.register_blueprint(wifi_bp)
    app.testing = True
    with app.test_client() as c:
        yield c


@pytest.fixture(autouse=True)
def _clear_classified_targets():
    classification_service._classified_targets.clear()
    yield
    classification_service._classified_targets.clear()


def _record(bssid=KNOWN_DRONE_BSSID, label="known_drone", age_seconds=0):
    classification_service._classified_targets[bssid.upper()] = {
        "label": label,
        "classified_at": time.time() - age_seconds,
    }


def test_deauth_rejects_unclassified_bssid(client):
    resp = client.post("/deauth", json={"bssid": "AA:BB:CC:DD:EE:FF", "channel": 6, "confirmed": True})
    assert resp.status_code == 403
    assert "confirmed drone" in resp.get_json()["message"]


def test_deauth_rejects_stale_classification(client):
    _record(age_seconds=11 * 60)  # older than the 10-minute freshness window
    resp = client.post("/deauth", json={"bssid": KNOWN_DRONE_BSSID, "channel": 6, "confirmed": True})
    assert resp.status_code == 403


def test_deauth_accepts_fresh_known_drone(client, monkeypatch):
    _record(label="known_drone", age_seconds=0)
    captured = {}

    def fake_run_deauth_attack(bssid, channel, **kwargs):
        captured.update(bssid=bssid, channel=channel, **kwargs)
        return {"status": "success", "message": "ok"}

    monkeypatch.setattr("routes.wifi_routes.run_deauth_attack", fake_run_deauth_attack)
    resp = client.post("/deauth", json={"bssid": KNOWN_DRONE_BSSID, "channel": 6, "confirmed": True})
    assert resp.status_code == 200
    assert captured["bssid"] == KNOWN_DRONE_BSSID


def test_deauth_accepts_fresh_suspected_drone(client, monkeypatch):
    _record(label="suspected_drone", age_seconds=0)
    monkeypatch.setattr("routes.wifi_routes.run_deauth_attack", lambda *a, **k: {"status": "success"})
    resp = client.post("/deauth", json={"bssid": KNOWN_DRONE_BSSID, "channel": 6, "confirmed": True})
    assert resp.status_code == 200


def test_deauth_requires_confirmed_flag(client):
    _record()
    resp_missing = client.post("/deauth", json={"bssid": KNOWN_DRONE_BSSID, "channel": 6})
    assert resp_missing.status_code == 400

    resp_false = client.post("/deauth", json={"bssid": KNOWN_DRONE_BSSID, "channel": 6, "confirmed": False})
    assert resp_false.status_code == 400


def test_deauth_passes_bounded_count_to_run_deauth_attack(client, monkeypatch):
    _record()
    captured = {}

    def fake_run_deauth_attack(bssid, channel, count=0, **kwargs):
        captured["count"] = count
        return {"status": "success"}

    monkeypatch.setattr("routes.wifi_routes.run_deauth_attack", fake_run_deauth_attack)
    client.post("/deauth", json={"bssid": KNOWN_DRONE_BSSID, "channel": 6, "confirmed": True})
    assert 0 < captured["count"] < 10_000  # bounded, not the unbounded default of 0

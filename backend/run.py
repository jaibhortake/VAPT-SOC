import os

from flask import Flask
from flask_cors import CORS

from routes.wifi_routes import wifi_bp
from routes.hackrf_routes import hackrf_bp
from routes.drones_routes import drones_bp
from routes.misc_routes import misc_bp
from routes.fusion_routes import fusion_bp
from utils.platform_utils import is_windows

# Restrict CORS to the frontend's own origin(s) instead of allowing any
# site (CORS(app) with no args allows "*"). Override with a comma-
# separated FRONTEND_ORIGIN env var for other deployments.
DEFAULT_FRONTEND_ORIGINS = "http://localhost:5173,http://127.0.0.1:5173"


def create_app():
    app = Flask(__name__)
    origins = [o.strip() for o in os.environ.get("FRONTEND_ORIGIN", DEFAULT_FRONTEND_ORIGINS).split(",") if o.strip()]
    CORS(app, origins=origins)
    app.register_blueprint(wifi_bp)
    app.register_blueprint(hackrf_bp)
    app.register_blueprint(drones_bp)
    app.register_blueprint(misc_bp)
    app.register_blueprint(fusion_bp)
    return app


app = create_app()

# Start background WiFi scan; on Windows pydbus is unavailable so we fall
# back to the netsh-based scanner which works fine in the same thread loop.
try:
    from services.wifi_services import start_scan_thread
    start_scan_thread()
except Exception as e:
    print(f"[WARN] WiFi background scan could not start: {e}")


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)

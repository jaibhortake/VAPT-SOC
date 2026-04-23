from flask import Flask
from flask_cors import CORS

from routes.wifi_routes import wifi_bp
from routes.hackrf_routes import hackrf_bp
from routes.drones_routes import drones_bp
from routes.misc_routes import misc_bp
from services.wifi_services import start_scan_thread


def create_app():
    app = Flask(__name__)
    CORS(app)
    app.register_blueprint(wifi_bp)
    app.register_blueprint(hackrf_bp)
    app.register_blueprint(drones_bp)
    app.register_blueprint(misc_bp)
    return app


app = create_app()
start_scan_thread()


if __name__ == '__main__':
    app.run(host='localhost', port=5000)



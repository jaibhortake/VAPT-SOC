# DroneSec: Comprehensive Drone Detection & Security System

## 🚀 Overview
DroneSec is a full-stack, research-grade framework for drone detection, RF analysis, and WiFi scanning. It integrates computer vision (YOLOv8/YOLO11), software-defined radio (HackRF SDR), and network analysis into a unified real-time dashboard.

**Runs on Windows and Linux.**

---

[📹 Watch the demo](docs/media/demo.mp4) — Wi-Fi classification, RF spectral analysis, and the
fusion engine combining both into one confidence score. GitHub renders this as a clickable
download; for an inline auto-playing player, open this file in the GitHub web editor and
drag-and-drop `docs/media/demo.mp4` in at this spot.

---

## ✨ Key Features
- **Computer Vision Drone Detection** — YOLOv8/YOLO11 models with real-time webcam feed
- **RF & SDR Integration (HackRF)** — capture/transmit wideband RF signals, plus FFT/PSD-based
  spectral analysis that flags in-band peaks as potential drone RF activity (`POST /analyze`,
  see [`docs/RF_ANALYSIS.md`](docs/RF_ANALYSIS.md))
- **WiFi & Network Scanning** — discover nearby networks; deauth & handshake cracking on Linux
- **Drone Classification Engine** — SSID pattern + MAC OUI + RSSI confidence scoring, labelling
  each scanned network Known/Suspected/Unknown drone (`GET /scan/classified`)
- **Multi-Sensor Fusion** — combines vision, RF and Wi-Fi confidence into one weighted threat
  verdict (`GET /fusion/status`, see [`docs/FUSION_ENGINE.md`](docs/FUSION_ENGINE.md))
- **Flight Data Extraction (DroneXtract)** — parse CSV/KML/GPX flight logs, visualize flight paths
- **Real-Time Dashboard** — React + Vite + Tailwind with collapsible sidebar navigation
- **MAC Vendor Lookup** — OUI database for BSSID identification
- **Map View** — Leaflet-based geolocation map

---

## 🛠️ Tech Stack

### Backend (Python/Flask)
- Flask, Flask-SocketIO, Flask-CORS
- ultralytics (YOLOv8), opencv-python
- psutil, scipy, numpy
- **Linux extras:** pydbus (NetworkManager), pyhackrf, pywifi, pexpect
- **Windows extras:** pywifi, comtypes

### Frontend (React/Vite)
- React 19, Vite, Tailwind CSS v4
- Lucide React icons
- leaflet / react-leaflet
- axios, socket.io-client, react-router-dom

### DroneXtract (Go)
- Telemetry parser compiled from `backend/DroneXtract/` Go source

---

## ⚙️ Setup

### Prerequisites
- Python 3.9+, Node.js 18+, Git
- Go 1.20+ (to compile DroneXtract)
- HackRF One hardware (optional, for RF features)

### 1. Clone
```bash
git clone https://github.com/jaibhortake/VAPT-SOC.git
cd VAPT-SOC
```

### 2. Backend

```bash
cd backend
python -m venv venv

# Windows
venv\Scripts\activate
# Linux/macOS
source venv/bin/activate

pip install -r requirements.txt

# Windows — install Windows-specific extras
pip install -r requirements-windows.txt

# Linux — install Linux-specific extras (pydbus, pyhackrf, etc.)
pip install -r requirements-linux.txt
```

Start the backend:
```bash
python run.py
```
Server runs at `http://localhost:5000`.

### 3. Frontend

```bash
cd frontend
npm install
npm run dev
```
Dashboard at `http://localhost:5173`.

### 4. Build DroneXtract

**Linux/macOS:**
```bash
cd backend/DroneXtract
go build -o dronextract
```

**Windows:**
```bash
cd backend\DroneXtract
go build -o dronextract.exe
```

---

## 🪟 Windows Notes

| Feature | Windows support |
|---|---|
| WiFi scanning | ✅ via `netsh wlan show networks` |
| Drone detection (YOLO + webcam) | ✅ |
| DroneXtract telemetry | ✅ (compile dronextract.exe first) |
| HackRF TX/RX | ✅ (install HackRF Windows USB drivers) |
| Monitor mode / deauth / aircrack | ❌ Linux only (aircrack-ng tools) |

---

## 📁 Repository Structure
```
VAPT-SOC/
├── backend/
│   ├── routes/           WiFi, HackRF, Drones, Misc blueprints
│   ├── services/         Core logic & background services
│   ├── utils/            Helper utilities (mac_lookup, platform_utils)
│   ├── DroneXtract/      Go-based telemetry parser
│   ├── outputs/          Generated outputs
│   ├── uploads/          CSV flight record uploads
│   ├── requirements.txt          Base (all platforms)
│   ├── requirements-linux.txt    Linux extras
│   ├── requirements-windows.txt  Windows extras
│   └── run.py            Entry point
├── frontend/src/
│   ├── component/        UI components
│   └── Services/         API connector layer
├── Drone_Model/          YOLO weights & training notebooks
└── test_dronextract.py   DroneXtract integration test
```

---

## 🧪 Running Tests

A pytest suite covers the new classification, RF analysis and fusion
modules (platform-dependent modules — YOLO/webcam, HackRF hardware,
monitor-mode Wi-Fi — are exercised through fixtures/mocks, not live hardware):
```bash
cd backend
python -m venv venv && source venv/bin/activate   # or venv\Scripts\activate on Windows
pip install -r requirements.txt
pip install pytest
pytest -q
```

## 📄 License
Educational, research, and authorized security testing use only. Comply with local RF laws (FCC, TRAI, etc.) when using HackRF equipment.

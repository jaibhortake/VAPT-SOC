# DroneSec: Comprehensive Drone Detection & Security System

## 🚀 Overview
DroneSec is a full-stack, research-grade framework designed for drone detection, radio frequency (RF) analysis, and WiFi scanning. Built as part of an advanced security infrastructure, this tool integrates computer vision, software-defined radio (SDR) capabilities, and network analysis into a singular, cohesive platform.

Whether tracking unauthorized uncrewed aerial vehicles (UAVs) using YOLO-based vision models, capturing RF signals via HackRF, or extracting telemetry data from flight logs, DroneSec provides a centralized dashboard for real-time monitoring and threat assessment.

## ✨ Key Features
- **Computer Vision Drone Detection:** Utilizes YOLOv8/YOLO11 models trained on custom drone datasets to accurately identify drones in real-time video feeds.
- **RF & SDR Integration (HackRF):** Employs `pyhackrf` to capture and analyze wideband RF signals, allowing for the detection of drone telemetry and control signals.
- **WiFi & Network Scanning:** Integrated WiFi scanning module to identify and geolocate devices or drone controllers operating on standard 802.11 bands.
- **Flight Data Extraction:** Includes the `DroneXtract` telemetry parsing module to parse CSV flight records, map flight paths, and visualize critical UAV data.
- **Real-Time Interactive Dashboard:** Built with React, Vite, and Leaflet, offering a seamless and dynamic UI for geolocation tracking and sensor data visualization.

---

## 🛠️ Architecture & Tech Stack

### Backend (Python/Flask)
- **Framework:** `Flask`, `Flask-SocketIO`
- **SDR & RF:** `pyhackrf`, `PyAudio`
- **Machine Learning:** `ultralytics` (YOLOv8), `opencv-python`
- **Networking:** `pywifi`, `scipy`, `numpy`

### Frontend (React/Vite)
- **Framework:** React 19, Vite
- **Styling:** Tailwind CSS, Lucide React
- **Mapping & Geolocation:** `leaflet`, `react-leaflet`
- **State & Communication:** `axios`, `socket.io-client`

### Machine Learning & Data
- **Models:** YOLOv8n, YOLO11n (`.pt` weights)
- **Training Environment:** Jupyter Notebooks (`Drone_Model` directory)

---

## ⚙️ Installation & Setup

### Prerequisites
- Python 3.9+
- Node.js 18+ & npm
- HackRF One (hardware, optional but recommended for RF features)
- Git

### 1. Clone the Repository
```bash
git clone https://github.com/jaibhortake/DroneSOC.git
cd DroneSOC
```

### 2. Backend Setup
Navigate to the backend directory and install the Python dependencies:
```bash
cd backend
python -m venv venv
# Windows
venv\Scripts\activate
# Linux/macOS
source venv/bin/activate

pip install -r requirements.txt
```
*Note: Depending on your OS, you may need to install HackRF drivers and libraries globally.*

To run the backend server:
```bash
python run.py
```
*Server runs on `localhost:5000` by default.*

### 3. Frontend Setup
Open a new terminal window, navigate to the frontend directory, and install npm dependencies:
```bash
cd frontend
npm install
```

To run the frontend development server:
```bash
npm run dev
```
*Access the dashboard at the URL provided by Vite (usually `http://localhost:5173`).*

---

## 🧠 Machine Learning Models
The `Drone_Model` directory contains the resources used to train the drone detection models:
- **Pre-trained Weights:** Includes baseline `yolo11n.pt` and `yolov8n.pt`.
- **Notebooks:** Use `FYP ndrone.ipynb` to retrain, validate, or test the models using the Ultralytics YOLO framework.

### ⚠️ Dataset Not Included
The training dataset (`drone_mil.v1i.yolov8.zip`, ~289 MB) is **not included** in this repository due to GitHub's 100 MB file size limit.

To set up the dataset locally:
1. Download the dataset from [Roboflow Universe — Drone Military Dataset](https://universe.roboflow.com/) or the original source.
2. Place the extracted dataset folder inside `Drone_Model/drone_mil.v1i.yolov8/`.
3. Run the training notebook `FYP ndrone.ipynb` to generate model weights.

Alternatively, the pre-trained `.pt` weight files included in the repository (`yolo11n.pt`, `yolov8n.pt`) can be used directly for inference without retraining.

---

## 📁 Repository Structure
```
DroneSOC/
├── backend/               # Flask API server
│   ├── routes/            # API route blueprints (WiFi, HackRF, Drones, Misc)
│   ├── services/          # Core business logic & background services
│   ├── utils/             # Helper utilities
│   ├── DroneXtract/       # Telemetry parsing module
│   ├── hackrf_control_system/  # HackRF SDR control
│   ├── outputs/           # Generated telemetry & path analysis outputs
│   ├── uploads/           # CSV flight record uploads
│   └── run.py             # Application entry point
├── frontend/              # React + Vite dashboard
│   └── src/
│       └── component/     # UI components (drone_detection, maps, etc.)
├── Drone_Model/           # ML training notebooks & YOLO weights
│   ├── yolo11n.pt
│   ├── yolov8n.pt
│   └── FYP ndrone.ipynb
└── test_dronextract.py    # Integration test for DroneXtract module
```

---

## 📄 License
This project is intended for educational, research, and authorized security testing purposes. Please ensure compliance with local RF transmission laws (e.g., FCC regulations) when utilizing HackRF equipment.

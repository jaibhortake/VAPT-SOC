from __future__ import annotations

import os
import threading
import time
import base64
from collections import deque
from datetime import datetime
from typing import Dict, List, Optional

try:
    from ultralytics import YOLO
except Exception:  # pragma: no cover - optional dependency errors
    YOLO = None

try:
    import cv2
    import numpy as np
except Exception:  # pragma: no cover - optional dependency errors
    cv2 = None
    np = None


SERVICES_DIR = os.path.dirname(__file__)
BACKEND_DIR = os.path.dirname(SERVICES_DIR)
PROJECT_ROOT = os.path.dirname(BACKEND_DIR)

DEFAULT_MODEL_PATH = os.path.join(
    PROJECT_ROOT,
    "Drone_Model",
    "yolo_results",
    "yolov8_drone_model11",
    "weights",
    "best.pt",
)

_model = None
_detector_thread: threading.Thread | None = None
_stop_event = threading.Event()
_status_lock = threading.Lock()
_frame_lock = threading.Lock()
_detections_lock = threading.Lock()

_status = "idle"
_last_error = None
_latest_frame: Optional[bytes] = None
_detections: deque = deque(maxlen=100)  # Store last 100 detections


def _set_status(value: str, error: str | None = None):
    global _status, _last_error
    with _status_lock:
        _status = value
        _last_error = error


def _load_model(model_path: str = DEFAULT_MODEL_PATH):
    global _model
    if _model is None:
        if YOLO is None:
            raise RuntimeError(
                "ultralytics is not installed. Please install the backend requirements."
            )
        if not os.path.exists(model_path):
            raise FileNotFoundError(f"Model weights not found at {model_path}")
        _model = YOLO(model_path)
    return _model


def _add_detection(result, frame_time: datetime):
    """Extract detection information and add to detections list."""
    if cv2 is None or np is None:
        return
    
    detections_list = []
    if result.boxes is not None and len(result.boxes) > 0:
        boxes = result.boxes
        for i in range(len(boxes)):
            box = boxes[i]
            # Get bounding box coordinates
            x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
            
            # Get confidence
            conf = float(box.conf[0].cpu().numpy())
            
            # Get class (if available)
            cls = int(box.cls[0].cpu().numpy()) if box.cls is not None else 0
            
            detection = {
                "id": len(_detections) + i,
                "timestamp": frame_time.isoformat(),
                "confidence": round(conf, 3),
                "bbox": {
                    "x1": round(float(x1), 2),
                    "y1": round(float(y1), 2),
                    "x2": round(float(x2), 2),
                    "y2": round(float(y2), 2),
                },
                "center": {
                    "x": round(float((x1 + x2) / 2), 2),
                    "y": round(float((y1 + y2) / 2), 2),
                },
                "width": round(float(x2 - x1), 2),
                "height": round(float(y2 - y1), 2),
                "area": round(float((x2 - x1) * (y2 - y1)), 2),
                "class": cls,
            }
            detections_list.append(detection)
    
    if detections_list:
        with _detections_lock:
            _detections.extend(detections_list)


def _run_detector(confidence: float, source_index: int):
    """Run detector in background thread, updating frames and detections."""
    global _detector_thread, _latest_frame
    cap = None
    try:
        model = _load_model()
        if cv2 is None:
            raise RuntimeError("opencv-python is not installed.")
        if np is None:
            raise RuntimeError("numpy is not installed.")
        
        cap = cv2.VideoCapture(source_index)
        if not cap.isOpened():
            raise RuntimeError("Unable to access webcam. Please check camera permissions.")
        
        # Set camera properties for better performance
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        
        _set_status("running")
        
        while not _stop_event.is_set():
            ret, frame = cap.read()
            if not ret:
                raise RuntimeError("Failed to read frame from webcam.")
            
            frame_time = datetime.now()
            
            # Run inference
            results = model.predict(frame, conf=confidence, stream=False, verbose=False)
            result = results[0]
            
            # Annotate frame with detections
            annotated = result.plot()
            
            # Add detections to list
            _add_detection(result, frame_time)
            
            # Encode frame as JPEG for streaming
            ret, buffer = cv2.imencode('.jpg', annotated, [cv2.IMWRITE_JPEG_QUALITY, 85])
            if ret:
                with _frame_lock:
                    _latest_frame = buffer.tobytes()
            
            # Small delay to prevent overwhelming the system
            time.sleep(0.033)  # ~30 FPS
        
        _set_status("idle")
    except Exception as exc:  # pragma: no cover - runtime safety
        _set_status("error", str(exc))
    finally:
        if cap is not None:
            cap.release()
        _stop_event.clear()
        _detector_thread = None
        with _frame_lock:
            _latest_frame = None


def start_drone_detection(confidence: float = 0.35, source_index: int = 0):
    """Start drone detection in background thread."""
    global _detector_thread
    
    # Check current status
    with _status_lock:
        current_status = _status
    
    # If already running or starting, return error
    if current_status in {"running", "starting"}:
        if _detector_thread and _detector_thread.is_alive():
            return {"status": "error", "message": "Drone detection is already running."}
        else:
            # Thread is dead but status wasn't updated, fix it
            _set_status("idle")
    
    # If stopping, wait a bit for it to finish
    if current_status == "stopping":
        # Wait up to 1 second for stop to complete
        for _ in range(10):
            time.sleep(0.1)
            with _status_lock:
                if _status != "stopping":
                    break
    
    # Double-check after waiting
    with _status_lock:
        if _status in {"running", "starting"}:
            return {"status": "error", "message": "Drone detection is already running."}
    
    # Clear previous detections
    with _detections_lock:
        _detections.clear()
    
    _stop_event.clear()
    _set_status("starting")
    _detector_thread = threading.Thread(
        target=_run_detector, args=(confidence, source_index), daemon=True
    )
    _detector_thread.start()
    time.sleep(0.5)  # Give it time to initialize
    status = get_drone_detection_status()
    if status["state"] == "error":
        return {"status": "error", "message": status.get("last_error", "Unknown error")}
    return {
        "status": "success",
        "message": "Drone detection started successfully.",
    }


def stop_drone_detection():
    """Stop drone detection and release resources."""
    global _latest_frame, _detector_thread
    with _status_lock:
        current_status = _status
    
    # If already idle or stopping, return appropriate status
    if current_status == "idle":
        return {"status": "idle", "message": "Drone detection is not running."}
    
    # Set status to stopping first
    _set_status("stopping")
    
    # Check if thread exists and is alive
    if _detector_thread is not None:
        try:
            if _detector_thread.is_alive():
                _stop_event.set()
                
                # Wait for thread to finish (with timeout)
                _detector_thread.join(timeout=3.0)
                
                # If thread is still alive after timeout, force cleanup
                if _detector_thread is not None and _detector_thread.is_alive():
                    _set_status("idle", "Thread did not stop gracefully")
                else:
                    _set_status("idle")
            else:
                # Thread exists but is not alive, just set status to idle
                _set_status("idle")
        except (AttributeError, RuntimeError):
            # Thread object is invalid, just set status to idle
            _set_status("idle")
    else:
        # Thread doesn't exist, just set status to idle
        _set_status("idle")
    
    # Clear frame
    with _frame_lock:
        _latest_frame = None
    
    # Clear detections
    with _detections_lock:
        _detections.clear()
    
    return {"status": "success", "message": "Drone detection stopped."}


def get_drone_detection_status():
    """Get current detection status."""
    global _detector_thread, _status, _last_error
    try:
        # Check thread status outside the lock to avoid deadlocks
        thread_alive = False
        if _detector_thread is not None:
            try:
                thread_alive = _detector_thread.is_alive()
            except (AttributeError, RuntimeError):
                # Thread object is invalid or has been destroyed
                thread_alive = False
        
        with _status_lock:
            state = _status
            # If status says running/starting but thread is dead, fix it
            if state in {"running", "starting"} and not thread_alive:
                state = "idle"
                _status = "idle"
            
            return {
                "state": state,
                "last_error": _last_error,
                "running": state in {"running", "starting"},
            }
    except Exception as e:
        # Fallback if anything goes wrong
        return {
            "state": "error",
            "last_error": str(e),
            "running": False,
        }


def get_latest_frame() -> Optional[bytes]:
    """Get the latest annotated frame for streaming."""
    with _frame_lock:
        return _latest_frame


def get_detections(limit: int = 50) -> List[Dict]:
    """Get list of detected drones with specifications."""
    with _detections_lock:
        # Return most recent detections
        detections_list = list(_detections)
        return detections_list[-limit:] if len(detections_list) > limit else detections_list


def get_detection_stats() -> Dict:
    """Get statistics about detections."""
    with _detections_lock:
        detections_list = list(_detections)
        if not detections_list:
            return {
                "total": 0,
                "unique_frames": 0,
                "avg_confidence": 0.0,
                "latest_detection": None,
            }
        
        # Count unique timestamps (approximate unique frames)
        timestamps = set(d["timestamp"] for d in detections_list)
        
        # Calculate average confidence
        avg_conf = sum(d["confidence"] for d in detections_list) / len(detections_list)
        
        return {
            "total": len(detections_list),
            "unique_frames": len(timestamps),
            "avg_confidence": round(avg_conf, 3),
            "latest_detection": detections_list[-1] if detections_list else None,
        }

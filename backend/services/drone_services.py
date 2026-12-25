import os
import sys
import datetime
import subprocess
import re

from werkzeug.utils import secure_filename

from utils.platform_utils import is_windows
from utils.file_utils import (
    PARSE_OUTPUT_DIR,
    ANALYZE_OUTPUT_DIR,
    PATH_ANALYZE_OUTPUT_DIR,
    TELEMETRY_OUTPUT_DIR,
)

# Telemetry indicator mapping
TELEMETRY_INDICATOR_MAP = {
    "Height Above Takeoff (feet)": 1,
    "Height Above Ground at Drone Location (feet)": 2,
    "Ground Elevation at Drone Location (feet)": 3,
    "Altitude Above Sea Level (feet)": 5,
    "Height Sonar (feet)": 6,
    "Speed (mph)": 7,
    "Distance (feet)": 8,
    "Mileage (feet)": 9,
    "Satellites": 10,
    "GPS Level": 11,
    "Voltage (V)": 12,
    "Max Altitude (feet)": 13,
    "Max Ascent (feet)": 14,
    "Max Speed (mph)": 15,
    "Max Distance (feet)": 16,
    "X Speed (mph)": 17,
    "Y Speed (mph)": 18,
    "Z Speed (mph)": 19,
    "Compass Heading (degrees)": 20,
    "Pitch (degrees)": 21,
    "Roll (degrees)": 22,
    "RC Elevator": 23,
    "RC Aileron": 24,
    "RC Throttle": 25,
    "RC Rudder": 26,
    "RC Elevator (percent)": 27,
    "RC Aileron (percent)": 28,
    "RC Throttle (percent)": 29,
    "RC Rudder (percent)": 30,
    "Gimbal Heading (degrees)": 31,
    "Gimbal Pitch (degrees)": 32,
    "Gimbal Roll (degrees)": 33,
    "Battery Percent": 34,
    "Voltage Cell 1": 35,
    "Voltage Cell 2": 36,
    "Voltage Cell 3": 37,
    "Voltage Cell 4": 38,
    "Voltage Cell 5": 39,
    "Voltage Cell 6": 40,
    "Current (A)": 41,
    "Battery Temperature (F)": 42,
    "Altitude (feet)": 43,
    "Ascent (feet)": 44,
    "Flyc State Raw": 45,
    "Back to Main Menu": 46,
    "Exit DroneXtract": 0,
}


def save_upload(file_storage) -> str:
    uploads_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "uploads")
    os.makedirs(uploads_dir, exist_ok=True)
    filename = secure_filename(file_storage.filename)
    filepath = os.path.join(uploads_dir, filename)
    file_storage.save(filepath)
    return filepath


def _dronextract_paths():
    dronextract_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "DroneXtract")
    # On Windows look for dronextract.exe, on Linux plain binary
    binary = "dronextract.exe" if is_windows() else "dronextract"
    dronextract_path = os.path.join(dronextract_dir, binary)
    return dronextract_dir, dronextract_path


def _dronextract_available() -> bool:
    _, path = _dronextract_paths()
    return os.path.isfile(path)


def _run_dronextract(inputs: list, timeout: int = 120):
    """
    Spawn the dronextract binary and feed it a sequence of line inputs via stdin.
    Returns (stdout_text, stderr_text, returncode).
    Works on both Windows and Linux — no PTY / pexpect dependency.
    """
    dronextract_dir, dronextract_path = _dronextract_paths()

    if not os.path.isfile(dronextract_path):
        raise FileNotFoundError(
            f"dronextract binary not found at {dronextract_path}. "
            "On Windows, compile the Go source: cd backend/DroneXtract && go build -o dronextract.exe"
        )

    stdin_text = "\n".join(str(i) for i in inputs) + "\n"

    kwargs = dict(
        input=stdin_text,
        capture_output=True,
        text=True,
        timeout=timeout,
        cwd=dronextract_dir,
    )
    # On Windows avoid creating a console window
    if is_windows():
        kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW  # type: ignore[attr-defined]

    result = subprocess.run([dronextract_path], **kwargs)
    return result.stdout, result.stderr, result.returncode


def drone_parse(filepath: str):
    if not _dronextract_available():
        return None, _build_instructions()

    outpath = os.path.join(
        PARSE_OUTPUT_DIR,
        os.path.basename(filepath) + str(datetime.datetime.now()) + "_parsed.json",
    )
    filetype = os.path.splitext(filepath)[1].lower().replace(".", "")
    filetype_map = {"csv": "1", "kml": "2", "gpx": "3"}
    ft = filetype_map.get(filetype)
    if ft is None:
        return None, f"Unsupported file type: {filetype}"

    try:
        stdout, stderr, rc = _run_dronextract(["1", ft, filepath, "0"])
        with open(outpath, "w") as f:
            f.write(stdout)
        return outpath, None
    except FileNotFoundError as e:
        return None, str(e)
    except subprocess.TimeoutExpired:
        return None, "DroneXtract timed out"
    except Exception as e:
        return None, str(e)


def drone_analyze(filepath: str):
    if not _dronextract_available():
        return None, _build_instructions()

    outpath = os.path.join(
        ANALYZE_OUTPUT_DIR,
        os.path.basename(filepath) + str(datetime.datetime.now()) + "_analyze_output.txt",
    )
    try:
        stdout, stderr, rc = _run_dronextract(["4", filepath, "0"])
        with open(outpath, "w") as f:
            f.write(stdout)
        return outpath, None
    except FileNotFoundError as e:
        return None, str(e)
    except subprocess.TimeoutExpired:
        return None, "DroneXtract timed out"
    except Exception as e:
        return None, str(e)


def drone_telemetry(filepath: str, mode: str, indicator_name: str | None):
    if not _dronextract_available():
        return None, _build_instructions()

    if mode == "flight_map":
        outdir = PATH_ANALYZE_OUTPUT_DIR
        base = os.path.splitext(os.path.basename(filepath))[0]
        outpath = os.path.join(
            outdir,
            f"{base}_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}_flight_map.png",
        )
        try:
            stdout, stderr, rc = _run_dronextract(["2", "1", filepath, outpath, "0"])
            return outpath, None
        except FileNotFoundError as e:
            return None, str(e)
        except subprocess.TimeoutExpired:
            return None, "DroneXtract timed out"
        except Exception as e:
            return None, str(e)
    else:
        outdir = TELEMETRY_OUTPUT_DIR
        base = os.path.splitext(os.path.basename(filepath))[0]
        outpath = os.path.join(
            outdir,
            f"{base}_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}_telemetry.txt",
        )
        indicator_num = TELEMETRY_INDICATOR_MAP.get(indicator_name, 1)
        try:
            stdout, stderr, rc = _run_dronextract(["2", "2", filepath, str(indicator_num), "0"])
            output_clean = re.sub(r"\x1b\[[0-9;]*m", "", stdout)
            if indicator_name and indicator_name in output_clean:
                parts = output_clean.split(indicator_name, 1)
                if len(parts) > 1:
                    output_clean = indicator_name + parts[1]
            banner_pattern = r"\n\s*_{5,}|Created by Angelina|DJI Drone Digital Forensics Toolkit"
            split_result = re.split(banner_pattern, output_clean)
            ascii_graph_section = split_result[0].strip()
            with open(outpath, "w") as f:
                f.write(ascii_graph_section)
            return outpath, None
        except FileNotFoundError as e:
            return None, str(e)
        except subprocess.TimeoutExpired:
            return None, "DroneXtract timed out"
        except Exception as e:
            return None, str(e)


def _build_instructions() -> str:
    if is_windows():
        return (
            "dronextract.exe not found. Build it: "
            "cd backend\\DroneXtract && go build -o dronextract.exe"
        )
    return (
        "dronextract binary not found. Build it: "
        "cd backend/DroneXtract && go build -o dronextract"
    )

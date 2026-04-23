import os
import datetime
import subprocess
import pexpect
import re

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
    "Ground Elevation at Drone Location (feet)": 4,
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
    "Exit DroneXtract": 0
}


def save_upload(file_storage) -> str:
    filepath = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'uploads', file_storage.filename)
    file_storage.save(filepath)
    return filepath


def _dronextract_paths():
    dronextract_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'DroneXtract')
    dronextract_path = os.path.join(dronextract_dir, 'dronextract')
    return dronextract_dir, dronextract_path


def drone_parse(filepath: str):
    outpath = os.path.join(PARSE_OUTPUT_DIR, os.path.basename(filepath) + str(datetime.datetime.now()) + "_parsed.json")
    filetype = os.path.splitext(filepath)[1].lower().replace('.', '')
    filetype_map = {'csv': '1', 'kml': '2', 'gpx': '3'}
    dronextract_dir, dronextract_path = _dronextract_paths()

    child = pexpect.spawn(
        dronextract_path,
        encoding='utf-8',
        timeout=120,
        cwd=dronextract_dir,
        env=os.environ.copy()
    )
    idx = child.expect([r'INPUT', pexpect.EOF, pexpect.TIMEOUT], timeout=20)
    if idx != 0:
        return None, 'DroneXtract did not prompt as expected'
    child.sendline('1')
    idx = child.expect([r'INPUT', pexpect.EOF, pexpect.TIMEOUT], timeout=20)
    if idx != 0:
        return None, 'DroneXtract did not prompt for filetype as expected'
    child.sendline(filetype_map[filetype])
    idx = child.expect([r'FILE PATH', pexpect.EOF, pexpect.TIMEOUT], timeout=20)
    if idx != 0:
        return None, 'DroneXtract did not prompt for file path as expected'
    child.sendline(filepath)
    try:
        idx = child.expect([r'ENTER INPUT\s*>', pexpect.EOF, pexpect.TIMEOUT], timeout=30)
        output = child.before
    except Exception:
        output = child.before
    try:
        child.sendline('0')
        child.expect(pexpect.EOF, timeout=10)
    except Exception:
        pass
    with open(outpath, 'w') as f:
        f.write(output)
    return outpath, None


def drone_analyze(filepath: str):
    outpath = os.path.join(ANALYZE_OUTPUT_DIR, os.path.basename(filepath) + str(datetime.datetime.now()) + "_analyze_output.txt")
    dronextract_dir, dronextract_path = _dronextract_paths()
    child = pexpect.spawn(
        dronextract_path,
        encoding='utf-8',
        timeout=120,
        cwd=dronextract_dir,
        env=os.environ.copy()
    )
    idx = child.expect([r'INPUT', pexpect.EOF, pexpect.TIMEOUT], timeout=60)
    if idx != 0:
        return None, 'DroneXtract did not prompt as expected'
    child.sendline('4')
    idx = child.expect([r'FILE PATH', pexpect.EOF, pexpect.TIMEOUT], timeout=60)
    if idx != 0:
        return None, 'DroneXtract did not prompt for file path as expected'
    child.sendline(filepath)
    idx = child.expect([r'ENTER INPUT\s*>', pexpect.EOF, pexpect.TIMEOUT], timeout=120)
    output = child.before
    try:
        child.sendline('0')
        child.expect(pexpect.EOF, timeout=10)
    except Exception:
        pass
    with open(outpath, 'w') as f:
        f.write(output)
    return outpath, None


def drone_telemetry(filepath: str, mode: str, indicator_name: str | None):
    import re
    dronextract_dir, dronextract_path = _dronextract_paths()
    if mode == 'flight_map':
        outdir = PATH_ANALYZE_OUTPUT_DIR
        base = os.path.splitext(os.path.basename(filepath))[0]
        outpath = os.path.join(outdir, f"{base}_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}_flight_map.png")
    else:
        outdir = TELEMETRY_OUTPUT_DIR
        base = os.path.splitext(os.path.basename(filepath))[0]
        outpath = os.path.join(outdir, f"{base}_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}_telemetry.txt")

    child = pexpect.spawn(
        dronextract_path,
        encoding='utf-8',
        timeout=120,
        cwd=dronextract_dir,
        env=os.environ.copy()
    )
    idx = child.expect([r'INPUT', pexpect.EOF, pexpect.TIMEOUT], timeout=30)
    if idx != 0:
        return None, 'DroneXtract did not prompt as expected'
    child.sendline('2')
    idx = child.expect([r'INPUT', pexpect.EOF, pexpect.TIMEOUT], timeout=30)
    if idx != 0:
        return None, 'DroneXtract did not prompt for telemetry mapping as expected'
    if mode == 'flight_map':
        child.sendline('1')
        idx = child.expect([r'FILE PATH', pexpect.EOF, pexpect.TIMEOUT], timeout=30)
        if idx != 0:
            return None, 'DroneXtract did not prompt for file path as expected'
        child.sendline(filepath)
        idx = child.expect([r'OUTPUT PATH', pexpect.EOF, pexpect.TIMEOUT], timeout=30)
        if idx != 0:
            return None, 'DroneXtract did not prompt for output path as expected'
        child.sendline(outpath)
        idx = child.expect([r'ENTER INPUT\s*>', pexpect.EOF, pexpect.TIMEOUT], timeout=60)
        try:
            child.sendline('0')
            child.expect(pexpect.EOF, timeout=10)
        except Exception:
            pass
        return outpath, None
    else:
        child.sendline('2')
        idx = child.expect([r'FILE PATH', pexpect.EOF, pexpect.TIMEOUT], timeout=30)
        if idx != 0:
            return None, 'DroneXtract did not prompt for file path as expected'
        child.sendline(filepath)
        idx = child.expect([r'Select Value to Visualize', pexpect.EOF, pexpect.TIMEOUT], timeout=30)
        if idx != 0:
            return None, 'DroneXtract did not prompt for indicator selection as expected'
            
        idx = child.expect([r'ENTER INPUT\s*>', pexpect.EOF, pexpect.TIMEOUT], timeout=30)
        if idx != 0:
            return None, 'DroneXtract did not prompt for input as expected'

        indicator_num = TELEMETRY_INDICATOR_MAP.get(indicator_name, 1)
        child.sendline(str(indicator_num))
        idx = child.expect([r'ENTER INPUT\s*>', pexpect.EOF, pexpect.TIMEOUT], timeout=60)
        output = child.before + (child.after if idx == 0 else "")
        try:
            child.sendline('0')
            child.expect(pexpect.EOF, timeout=10)
        except Exception:
            pass
        output_clean = re.sub(r'\x1b\[[0-9;]*m', '', output)
        if indicator_name and indicator_name in output_clean:
            # We want to match the first occurrence of the indicator name, which should be in the graph 
            # now that we've bypassed the menu.
            indicator_section = output_clean.split(indicator_name, 1)
            if len(indicator_section) > 1:
                output_clean = indicator_name + indicator_section[1]
        banner_pattern = r"\n\s*_{5,}|Created by Angelina|DJI Drone Digital Forensics Toolkit"
        split_result = re.split(banner_pattern, output_clean)
        ascii_graph_section = split_result[0].strip()
        with open(outpath, 'w') as f:
            f.write(ascii_graph_section)
        return outpath, None



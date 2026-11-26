import os
import sys
import subprocess

from utils.platform_utils import is_windows, check_command_available

running_tx = {}
running_rx = {}

# Use the same Python interpreter that is running the Flask app
_PYTHON = sys.executable


def list_hackrf_devices():
    if not check_command_available("hackrf_info"):
        return []
    output = subprocess.check_output(["hackrf_info"]).decode()
    devices = []
    for block in output.split("Found HackRF")[1:]:
        lines = block.strip().split("\n")
        serial_line = [l for l in lines if "Serial" in l]
        if serial_line:
            serial = serial_line[0].split(":")[-1].strip()
            devices.append(serial)
    return devices


def start_tx(serial, freq, rate, gain, file):
    try:
        cmd = [
            "hackrf_transfer",
            "-d", serial,
            "-f", str(freq),
            "-s", str(rate),
            "-x", str(gain),
            "-t", file
        ]
        process = subprocess.Popen(cmd)
        running_tx[serial] = process
        return {"status": "success", "message": f"Started TX on {serial}"}
    except Exception as e:
        return {"status": "error", "message": str(e)}


def stop_tx(serial):
    try:
        if serial in running_tx:
            running_tx[serial].terminate()
            del running_tx[serial]
            return {"status": "success", "message": f"Stopped TX on {serial}"}
        else:
            return {"status": "error", "message": f"No TX running for {serial}"}
    except Exception as e:
        return {"status": "error", "message": str(e)}


def start_rx(serial, freq, rate, gain, file):
    try:
        cmd = [
            "hackrf_transfer",
            "-d", serial,
            "-f", str(freq),
            "-s", str(rate),
            "-g", str(gain),
            "-r", file
        ]
        process = subprocess.Popen(cmd)
        running_rx[serial] = process
        return {"status": "success", "message": f"Started RX on {serial}"}
    except Exception as e:
        return {"status": "error", "message": str(e)}


def stop_rx(serial):
    try:
        if serial in running_rx:
            running_rx[serial].terminate()
            del running_rx[serial]
            return {"status": "success", "message": f"Stopped RX on {serial}"}
        else:
            return {"status": "error", "message": f"No RX running for {serial}"}
    except Exception as e:
        return {"status": "error", "message": str(e)}


def repeat_iq_file(src_path, dst_path, repeat_count):
    """Repeat an IQ file multiple times to increase duration."""
    with open(src_path, 'rb') as src:
        data = src.read()
    with open(dst_path, 'wb') as dst:
        for _ in range(repeat_count):
            dst.write(data)


def hackrf_transmit_audio(serial, frequency):
    """Transmit audio using HackRF."""
    audio_file = "input.wav"
    iq_file = "/tmp/audio.iq"
    iq_looped = "/tmp/audio_looped.iq"
    
    try:
        # 1. Convert audio to IQ using wbfm.py
        subprocess.run([_PYTHON, "wbfm.py", audio_file, iq_file], check=True)
        # 2. Repeat IQ file to increase duration (e.g., 50 times)
        repeat_iq_file(iq_file, iq_looped, 50)
        # 3. Transmit the looped IQ file
        subprocess.run([
            "hackrf_transfer",
            "-d", serial,
            "-t", iq_looped,
            "-f", str(int(frequency)),
            "-s", "2000000",
            "-x", "40"
        ], check=True)
        return {"status": "success", "message": "Audio transmitted"}
    except subprocess.CalledProcessError as e:
        return {"status": "error", "message": str(e)}



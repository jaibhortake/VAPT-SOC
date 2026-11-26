import platform
import sys

WINDOWS = platform.system() == "Windows"
LINUX = platform.system() == "Linux"
MACOS = platform.system() == "Darwin"


def is_windows() -> bool:
    return WINDOWS


def is_linux() -> bool:
    return LINUX


def get_platform() -> str:
    return platform.system()


def check_command_available(cmd: str) -> bool:
    import shutil
    return shutil.which(cmd) is not None


def get_wifi_interface_default() -> str:
    if WINDOWS:
        return ""  # discovered dynamically on Windows
    return "wlan0"  # sensible default; override via env/config

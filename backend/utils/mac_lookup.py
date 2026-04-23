import json
import os

_OUI_PATH = os.path.join(os.path.dirname(__file__), '..', 'latest_oui_lookup.json')
_OUI_PATH = os.path.abspath(_OUI_PATH)

with open(_OUI_PATH, 'r') as f:
    _MAC_VENDORS = json.load(f)

def lookup_vendor(mac_prefix: str) -> str:
    key = mac_prefix.upper().replace(':', '-')[:8]
    return _MAC_VENDORS.get(key, 'Vendor not found')



import os
import sys

# The backend's modules (services/, routes/, utils/) use top-level absolute
# imports (e.g. `from utils.mac_lookup import ...`) that assume the backend/
# directory itself is on sys.path (how run.py is normally launched: `python
# run.py` from inside backend/). Make that true for pytest too, regardless
# of which directory pytest is invoked from.
BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

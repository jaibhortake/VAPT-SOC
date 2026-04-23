"""
wifi.py file - now redirects to the modular structure.
This file is kept for backward compatibility but all functionality
has been moved to the modular structure in routes/, services/, and utils/.
"""

import threading
from run import app
from services.wifi_services import continuous_scan_loop

if __name__ == '__main__':
    # Start the continuous scanning thread for backward compatibility
    t = threading.Thread(target=continuous_scan_loop, daemon=True)
    t.start()
    # Run on all interfaces (0.0.0.0) to match main branch behavior
    app.run(host='0.0.0.0', port=5000)

import os

# Base directories
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
BACKEND_DIR = os.path.dirname(BASE_DIR)

# Output directories
PARSE_OUTPUT_DIR = os.path.join(BACKEND_DIR, 'outputs', 'parse')
ANALYZE_OUTPUT_DIR = os.path.join(BACKEND_DIR, 'outputs', 'analyze')
PATH_ANALYZE_OUTPUT_DIR = os.path.join(BACKEND_DIR, 'outputs', 'path_analysis')
TELEMETRY_OUTPUT_DIR = os.path.join(BACKEND_DIR, 'outputs', 'telemetry_visualization')

# Uploads
UPLOAD_FOLDER = os.path.join(BACKEND_DIR, 'uploads')

for path in [UPLOAD_FOLDER, PARSE_OUTPUT_DIR, ANALYZE_OUTPUT_DIR, PATH_ANALYZE_OUTPUT_DIR, TELEMETRY_OUTPUT_DIR]:
    os.makedirs(path, exist_ok=True)



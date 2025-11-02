import os, sys, pathlib
# ensure repository root is in sys.path for imports like 'app' and 'scripts'
ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

# create TEMP_UPLOAD_DIR if not exists
from backend.app import app
os.makedirs(app.config.get('TEMP_UPLOAD_DIR','./tmp_uploads'), exist_ok=True
)

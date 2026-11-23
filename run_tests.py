import os
import sys

# Ensure site-packages from .venv are in sys.path
venv_site = 'C:/VidBrief/.venv/Lib/site-packages'
if venv_site not in sys.path:
    sys.path.insert(0, venv_site)

backend_dir = 'C:/VidBrief/backend'
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

os.environ['TMP'] = 'C:/VidBrief'
os.environ['TEMP'] = 'C:/VidBrief'

import pytest

print(f"Running pytest {pytest.__version__} with Python {sys.version.split()[0]}...")
ret = pytest.main([
    'C:/VidBrief/backend/tests',
    '-c', 'C:/VidBrief/backend/pytest.ini',
    '-v',
])
print(f"Pytest exit code: {ret}")
sys.exit(ret)

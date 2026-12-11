import subprocess
import sys

from lampiao import __version__


def test_versao():
    r = subprocess.run([sys.executable, "-m", "lampiao", "--version"], capture_output=True, text=True, check=True)
    assert r.stdout.strip() == f"lampiao {__version__}"

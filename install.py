"""Install a self-contained zipapp in ~/.local/bin (Linux/FreeBSD)."""
import argparse
from pathlib import Path
import subprocess
import sys
import shutil
import os

root = Path(__file__).resolve().parent
target = Path.home() / ".local" / "bin" / "ipman"
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--uninstall", action="store_true")
args = parser.parse_args()
if os.name == "nt":
    parser.error("On Windows, run python -m ipman or python ipman.pyz instead.")
if args.uninstall:
    if target.is_file() and not target.is_symlink():
        # Do not silently remove another tool also named ipman.
        import zipfile
        try:
            with zipfile.ZipFile(target) as archive:
                if "ipman/core/operations.py" not in archive.namelist():
                    raise ValueError
        except (zipfile.BadZipFile, ValueError):
            parser.error(f"not an IPMan zipapp: {target}")
        target.unlink()
        print(f"Removed {target}")
    else:
        print(f"No IPMan installation found at {target}")
else:
    if target.exists() or target.is_symlink():
        parser.error(f"{target} already exists. Uninstall IPMan first if upgrading.")
    subprocess.run([sys.executable, str(root / "build.py")], check=True)
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(root / "ipman.pyz", target)
    target.chmod(0o755)
    print(f"Installed {target}")
    print('If needed: export PATH="$HOME/.local/bin:$PATH"')

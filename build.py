"""Build a standalone Python zipapp without external dependencies."""
from pathlib import Path
import shutil
import tempfile
import zipapp

root = Path(__file__).resolve().parent
with tempfile.TemporaryDirectory() as tmp:
    staging = Path(tmp)
    shutil.copytree(root / "ipman", staging / "ipman",
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    (staging / "__main__.py").write_text(
        "from ipman.cli import main\nraise SystemExit(main())\n", encoding="utf-8"
    )
    zipapp.create_archive(staging, root / "ipman.pyz",
                          interpreter="/usr/bin/env python3", compressed=True)
print(root / "ipman.pyz")

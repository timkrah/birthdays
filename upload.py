"""Uploads the built files to the web space via sftp, using [upload] in config.ini.

sftp rather than scp, because some hosts (e.g. IONOS webspace, restricted by rssh) allow sftp only.
"""
from __future__ import annotations  # type hints like list[dict] on older Python (Synology)

import configparser
import shutil
import subprocess
from pathlib import Path

CONFIG = Path(__file__).resolve().parent / "config.ini"


def upload(files: list[Path]) -> None:
    if not CONFIG.exists():
        raise FileNotFoundError(f"{CONFIG.name} missing: copy config.example.ini to config.ini and fill it in.")
    cfg = configparser.ConfigParser(interpolation=None)  # passwords may contain "%"
    cfg.read(CONFIG, encoding="utf-8")
    up = cfg["upload"]

    sftp = shutil.which("sftp")
    if not sftp:
        raise FileNotFoundError("sftp not found on PATH (Windows: install the OpenSSH client feature).")

    # "-b -" reads commands from stdin and implies BatchMode: fail instead of waiting for a password prompt.
    cmd = [sftp, "-b", "-", "-P", up.get("port", "22"), "-o", "ConnectTimeout=30"]
    if up.get("identity_file"):
        cmd += ["-i", up["identity_file"]]
    target = f"{up['user']}@{up['host']}"
    cmd.append(target)

    remote_dir = up["remote_dir"].rstrip("/") or "/"
    batch = "".join(f'put "{f.resolve().as_posix()}" "{remote_dir}/{f.name}"\n' for f in files)

    result = subprocess.run(cmd, input=batch, capture_output=True, text=True, timeout=300)
    if result.returncode != 0:
        raise RuntimeError(f"sftp to {target}:{remote_dir} failed ({result.returncode}): {result.stderr.strip()}")
    print(f"Uploaded {', '.join(f.name for f in files)} to {target}:{remote_dir}")

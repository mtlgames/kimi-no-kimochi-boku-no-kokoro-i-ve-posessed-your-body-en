"""Run the PCSX driver without a disc so the original BIOS shows the saved title."""
import runpy
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
from skill import SCRIPTS


def main():
    sys.path.append(SCRIPTS)
    launch = subprocess.Popen

    def no_disc(cmd, *args, **kwargs):
        if isinstance(cmd, list) and "-loadiso" in cmd:
            i = cmd.index("-loadiso")
            cmd = cmd[:i] + cmd[i+2:]
            cmd.remove("-fastboot")
        return launch(cmd, *args, **kwargs)

    with patch.object(subprocess, "Popen", no_disc):
        runpy.run_path(str(Path(SCRIPTS) / "emu.py"), run_name="__main__")


if __name__ == "__main__":
    main()

from __future__ import annotations

import argparse
import platform
import subprocess
import sys
from pathlib import Path


def version_of(module) -> str:
    return str(getattr(module, "__version__", "unknown"))


def quick_check() -> None:
    print("Iron Crow Music Frequency Studio v1.1")
    print(f"Python    : {sys.version.split()[0]} ({platform.architecture()[0]})")
    if sys.version_info < (3, 11) or sys.version_info >= (3, 14):
        raise RuntimeError("Python 3.11, 3.12 or 3.13 (64-bit) is required.")

    import PySide6
    import imageio_ffmpeg
    import numpy
    import pyqtgraph
    import soundfile

    print(f"PySide6   : {version_of(PySide6)}")
    print(f"pyqtgraph : {version_of(pyqtgraph)}")
    print(f"NumPy     : {version_of(numpy)}")
    print(f"SoundFile : {version_of(soundfile)}")
    print(f"imageio-ffmpeg: {version_of(imageio_ffmpeg)}")

    executable = Path(imageio_ffmpeg.get_ffmpeg_exe())
    if not executable.exists():
        raise RuntimeError(f"FFmpeg executable not found: {executable}")
    process = subprocess.run(
        [str(executable), "-version"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if process.returncode != 0:
        raise RuntimeError(process.stderr.strip() or "FFmpeg could not start.")
    first_line = process.stdout.splitlines()[0] if process.stdout else str(executable)
    print(f"FFmpeg    : {first_line}")
    print("QUICK CHECK PASSED")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--full", action="store_true", help="also run the audio engine self-test")
    args = parser.parse_args()
    try:
        quick_check()
        if args.full:
            from self_test import main as audio_test

            audio_test()
        return 0
    except Exception as exc:  # noqa: BLE001
        print(f"\nDIAGNOSTIC FAILED: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

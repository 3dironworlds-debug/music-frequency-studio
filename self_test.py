from __future__ import annotations

import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf

from frequency_studio.audio_engine import ConversionSettings, analyze_audio, retune_audio_file


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="frequency_studio_test_") as temp_name:
        root = Path(temp_name)
        sample_rate = 44_100
        time = np.arange(sample_rate * 2, dtype=np.float64) / sample_rate
        tone = (0.35 * np.sin(2 * np.pi * 440.0 * time)).astype(np.float32)
        stereo = np.column_stack([tone, tone * 0.9])
        source = root / "test_440.wav"
        sf.write(source, stereo, sample_rate, subtype="PCM_24")

        before = analyze_audio(source, max_seconds=2)
        output = retune_audio_file(
            source,
            ConversionSettings(
                source_reference_hz=440.0,
                target_reference_hz=528.0,
                output_format="wav",
                output_directory=root,
            ),
        )
        after = analyze_audio(output, max_seconds=2)

        print(f"Input dominant frequency : {before.dominant_frequency:.2f} Hz")
        print(f"Output dominant frequency: {after.dominant_frequency:.2f} Hz")
        print(f"Input/output duration     : {before.duration_seconds:.3f} / {after.duration_seconds:.3f} s")
        print(f"Output channels/sample rate: {after.channels} / {after.sample_rate}")

        assert abs(before.dominant_frequency - 440.0) < 2.0
        assert abs(after.dominant_frequency - 528.0) < 3.0
        assert abs(before.duration_seconds - after.duration_seconds) < 0.001
        assert after.channels == 2
        assert after.sample_rate == sample_rate

    print("\nSELF-TEST PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

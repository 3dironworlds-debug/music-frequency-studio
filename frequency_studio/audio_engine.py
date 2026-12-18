from __future__ import annotations

import math
import os
import shutil
import subprocess
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Iterable

import imageio_ffmpeg
import numpy as np
import soundfile as sf


SUPPORTED_INPUTS = {
    ".wav", ".mp3", ".flac", ".ogg", ".oga", ".m4a", ".aac", ".wma", ".aiff", ".aif", ".opus"
}
SUPPORTED_OUTPUTS = {"wav", "mp3", "flac", "ogg", "m4a"}


@dataclass(slots=True)
class AudioAnalysis:
    sample_rate: int
    channels: int
    duration_seconds: float
    dominant_frequency: float
    spectral_centroid: float
    peak_frequencies: list[tuple[float, float]]
    waveform_time: np.ndarray
    waveform_amplitude: np.ndarray
    spectrum_frequency: np.ndarray
    spectrum_db: np.ndarray


@dataclass(slots=True)
class ConversionSettings:
    source_reference_hz: float
    target_reference_hz: float
    output_format: str
    output_directory: Path
    mp3_bitrate: str = "320k"
    filename_suffix: bool = True

    @property
    def ratio(self) -> float:
        return self.target_reference_hz / self.source_reference_hz

    @property
    def semitone_shift(self) -> float:
        return 12.0 * math.log2(self.ratio)


class ConversionCancelled(RuntimeError):
    pass


def _creation_flags() -> int:
    return subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0


def ffmpeg_executable() -> str:
    executable = imageio_ffmpeg.get_ffmpeg_exe()
    if not executable or not Path(executable).exists():
        raise RuntimeError("فایل اجرایی FFmpeg پیدا نشد. فایل Repair_and_Run.bat را اجرا کنید.")
    return executable


def run_command(command: list[str]) -> None:
    process = subprocess.run(
        command,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
        creationflags=_creation_flags(),
        check=False,
    )
    if process.returncode != 0:
        tail = "\n".join(process.stderr.splitlines()[-20:])
        raise RuntimeError(f"FFmpeg با کد {process.returncode} متوقف شد:\n{tail}")


def _decode_to_wav(input_path: Path, work_dir: Path) -> Path:
    decoded = work_dir / "decoded.wav"
    command = [
        ffmpeg_executable(), "-hide_banner", "-loglevel", "error", "-y",
        "-i", str(input_path), "-vn", "-map", "0:a:0",
        "-c:a", "pcm_f32le", str(decoded),
    ]
    run_command(command)
    if not decoded.exists() or decoded.stat().st_size < 64:
        raise RuntimeError("رمزگشایی فایل صوتی خروجی معتبری تولید نکرد.")
    return decoded


def _safe_output_extension(requested: str, source_suffix: str) -> str:
    if requested == "same":
        candidate = source_suffix.lower().lstrip(".")
        return candidate if candidate in SUPPORTED_OUTPUTS else "wav"
    return requested if requested in SUPPORTED_OUTPUTS else "wav"


def _unique_output_path(input_path: Path, settings: ConversionSettings) -> Path:
    extension = _safe_output_extension(settings.output_format, input_path.suffix)
    suffix = (
        f"_{settings.source_reference_hz:g}to{settings.target_reference_hz:g}Hz"
        if settings.filename_suffix
        else "_converted"
    )
    base = settings.output_directory / f"{input_path.stem}{suffix}.{extension}"
    if not base.exists():
        return base
    for index in range(2, 10_000):
        candidate = base.with_name(f"{base.stem}_{index}{base.suffix}")
        if not candidate.exists():
            return candidate
    raise RuntimeError("امکان ساخت نام یکتای فایل خروجی وجود ندارد.")


def _encode_processed_audio(processed_wav: Path, original: Path, output: Path, bitrate: str) -> None:
    extension = output.suffix.lower()
    if extension == ".wav":
        codec_args = ["-c:a", "pcm_s24le"]
    elif extension == ".flac":
        codec_args = ["-c:a", "flac", "-compression_level", "8"]
    elif extension == ".ogg":
        codec_args = ["-c:a", "libvorbis", "-q:a", "8"]
    elif extension == ".m4a":
        codec_args = ["-c:a", "aac", "-b:a", bitrate]
    else:
        codec_args = ["-c:a", "libmp3lame", "-b:a", bitrate]

    command = [
        ffmpeg_executable(), "-hide_banner", "-loglevel", "error", "-y",
        "-i", str(processed_wav), "-i", str(original),
        "-map", "0:a:0", "-map_metadata", "1", "-vn",
        *codec_args, str(output),
    ]
    run_command(command)
    if not output.exists() or output.stat().st_size < 64:
        raise RuntimeError("فایل خروجی ساخته نشد.")


def _find_peaks_numpy(frequencies: np.ndarray, db: np.ndarray, limit: int = 10) -> list[tuple[float, float]]:
    if db.size < 3:
        return []
    local = np.flatnonzero((db[1:-1] > db[:-2]) & (db[1:-1] >= db[2:])) + 1
    local = local[db[local] >= -70.0]
    if local.size == 0:
        return []

    ranked = local[np.argsort(db[local])[::-1]]
    selected: list[int] = []
    # Avoid returning several adjacent FFT bins from the same spectral peak.
    minimum_spacing_hz = 8.0
    for index in ranked:
        frequency = float(frequencies[index])
        if all(abs(frequency - float(frequencies[chosen])) >= minimum_spacing_hz for chosen in selected):
            selected.append(int(index))
            if len(selected) >= limit:
                break
    return [(float(frequencies[index]), float(db[index])) for index in selected]


def analyze_audio(input_path: str | Path, max_seconds: float = 75.0) -> AudioAnalysis:
    if not math.isfinite(max_seconds) or max_seconds <= 0:
        raise ValueError("max_seconds must be finite and positive")
    path = Path(input_path)
    if not path.exists():
        raise FileNotFoundError(str(path))

    with tempfile.TemporaryDirectory(prefix="freqstudio_analysis_") as temp_name:
        decoded = _decode_to_wav(path, Path(temp_name))
        info = sf.info(decoded)
        channels = int(info.channels)
        sample_rate = int(info.samplerate)
        duration = float(info.frames / info.samplerate)
        frames_to_read = min(info.frames, int(max_seconds * info.samplerate))
        audio, _ = sf.read(decoded, frames=frames_to_read, dtype="float32", always_2d=True)

    if audio.size == 0:
        raise RuntimeError("فایل صوتی فاقد نمونه قابل تحلیل است.")

    sample_count = int(audio.shape[0])
    sample = audio.mean(axis=1).astype(np.float64, copy=False)
    sample -= float(np.mean(sample))
    if sample.size < 64:
        raise RuntimeError("فایل برای تحلیل طیف بسیار کوتاه است.")

    max_fft_samples = 2_000_000
    if sample.size > max_fft_samples:
        step = int(math.ceil(sample.size / max_fft_samples))
        sample = sample[::step]
        effective_sr = sample_rate / step
    else:
        effective_sr = float(sample_rate)

    window = np.hanning(sample.size)
    spectrum = np.abs(np.fft.rfft(sample * window))
    frequencies = np.fft.rfftfreq(sample.size, d=1.0 / effective_sr)
    maximum = float(np.max(spectrum))
    spectrum_db = 20.0 * np.log10(np.maximum(spectrum / maximum, 1e-12)) if maximum > 1e-12 else np.full_like(spectrum, -120.0)

    audible = (frequencies >= 20.0) & (frequencies <= min(20_000.0, effective_sr / 2.0))
    audible_freq = frequencies[audible]
    audible_db = spectrum_db[audible]
    audible_mag = spectrum[audible]

    if audible_freq.size == 0 or maximum <= 1e-12 or float(np.sum(audible_mag)) <= 0:
        dominant = 0.0
        centroid = 0.0
        peaks: list[tuple[float, float]] = []
    else:
        dominant = float(audible_freq[int(np.argmax(audible_mag))])
        centroid = float(np.sum(audible_freq * audible_mag) / np.sum(audible_mag))
        peaks = _find_peaks_numpy(audible_freq, audible_db)

    waveform_points = min(15_000, sample_count)
    indices = np.linspace(0, sample_count - 1, waveform_points, dtype=np.int64)
    waveform = audio.mean(axis=1)[indices]
    waveform_time = indices.astype(np.float64) / sample_rate

    spectrum_limit = audible_freq <= 10_000.0
    plot_freq = audible_freq[spectrum_limit]
    plot_db = audible_db[spectrum_limit]
    if plot_freq.size > 20_000:
        plot_indices = np.linspace(0, plot_freq.size - 1, 20_000, dtype=np.int64)
        plot_freq = plot_freq[plot_indices]
        plot_db = plot_db[plot_indices]

    return AudioAnalysis(
        sample_rate=sample_rate,
        channels=channels,
        duration_seconds=duration,
        dominant_frequency=dominant,
        spectral_centroid=centroid,
        peak_frequencies=peaks,
        waveform_time=waveform_time,
        waveform_amplitude=waveform.astype(np.float32),
        spectrum_frequency=plot_freq.astype(np.float32),
        spectrum_db=plot_db.astype(np.float32),
    )


def _atempo_chain(tempo: float) -> list[float]:
    if tempo <= 0 or not math.isfinite(tempo):
        raise ValueError("نسبت تمپو نامعتبر است.")
    values: list[float] = []
    remaining = tempo
    while remaining < 0.5:
        values.append(0.5)
        remaining /= 0.5
    while remaining > 2.0:
        values.append(2.0)
        remaining /= 2.0
    values.append(remaining)
    return values


def _pitch_shift_with_ffmpeg(
    decoded: Path,
    processed: Path,
    sample_rate: int,
    duration_seconds: float,
    ratio: float,
    report: Callable[[int, str], None],
    is_cancelled: Callable[[], bool] | None,
) -> None:
    adjusted_rate = sample_rate * ratio
    tempo_filters = ",".join(f"atempo={value:.12g}" for value in _atempo_chain(1.0 / ratio))
    audio_filter = (
        f"asetrate={adjusted_rate:.12g},aresample={sample_rate},"
        f"{tempo_filters},apad,atrim=duration={duration_seconds:.9f}"
    )
    command = [
        ffmpeg_executable(), "-hide_banner", "-loglevel", "error", "-y",
        "-i", str(decoded), "-filter:a", audio_filter,
        "-c:a", "pcm_f32le", "-progress", "pipe:1", "-nostats", str(processed),
    ]
    process = subprocess.Popen(
        command,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
        creationflags=_creation_flags(),
    )

    stderr_text = ""
    try:
        assert process.stdout is not None
        while True:
            if is_cancelled and is_cancelled():
                process.terminate()
                try:
                    process.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    process.kill()
                raise ConversionCancelled("پردازش توسط کاربر متوقف شد.")

            line = process.stdout.readline()
            if line:
                key, _, value = line.strip().partition("=")
                if key in {"out_time_ms", "out_time_us"} and duration_seconds > 0:
                    try:
                        microseconds = int(value)
                        fraction = min(1.0, microseconds / (duration_seconds * 1_000_000.0))
                        report(20 + int(60 * fraction), "Pitch shifting")
                    except ValueError:
                        pass
            elif process.poll() is not None:
                break
            else:
                time.sleep(0.03)

        assert process.stderr is not None
        stderr_text = process.stderr.read()
        if process.returncode != 0:
            tail = "\n".join(stderr_text.splitlines()[-20:])
            raise RuntimeError(f"تغییر کوک توسط FFmpeg ناموفق بود:\n{tail}")
    finally:
        if process.poll() is None:
            process.kill()
            process.wait()

    if not processed.exists() or processed.stat().st_size < 64:
        raise RuntimeError("مرحله تغییر کوک فایل معتبری تولید نکرد.")


def retune_audio_file(
    input_path: str | Path,
    settings: ConversionSettings,
    progress: Callable[[int, str], None] | None = None,
    is_cancelled: Callable[[], bool] | None = None,
) -> Path:
    source = Path(input_path)
    if not source.exists():
        raise FileNotFoundError(str(source))
    if settings.source_reference_hz <= 0 or settings.target_reference_hz <= 0:
        raise ValueError("فرکانس مبدأ و مقصد باید بیشتر از صفر باشند.")
    if not math.isfinite(settings.ratio) or settings.ratio <= 0:
        raise ValueError("نسبت تبدیل نامعتبر است.")

    if not 0.01 <= settings.ratio <= 200:
        raise ValueError("Unsupported pitch ratio")
    settings.output_directory.mkdir(parents=True, exist_ok=True)
    output = _unique_output_path(source, settings)

    def report(value: int, message: str) -> None:
        if progress:
            progress(max(0, min(100, value)), message)

    def check_cancelled() -> None:
        if is_cancelled and is_cancelled():
            raise ConversionCancelled("پردازش توسط کاربر متوقف شد.")

    with tempfile.TemporaryDirectory(prefix="freqstudio_convert_") as temp_name:
        work_dir = Path(temp_name)
        report(5, "Decoding audio")
        decoded = _decode_to_wav(source, work_dir)
        check_cancelled()

        info = sf.info(decoded)
        sample_rate = int(info.samplerate)
        duration_seconds = float(info.frames / info.samplerate)
        if duration_seconds <= 0:
            raise RuntimeError("مدت فایل صوتی نامعتبر است.")

        processed = work_dir / "processed.wav"
        if abs(settings.ratio - 1.0) < 1e-10:
            report(70, "No pitch change")
            shutil.copy2(decoded, processed)
        else:
            report(20, "Pitch shifting")
            _pitch_shift_with_ffmpeg(
                decoded,
                processed,
                sample_rate,
                duration_seconds,
                settings.ratio,
                report,
                is_cancelled,
            )
        check_cancelled()

        report(85, "Encoding output")
        # Encode privately, then publish without overwriting an existing file.
        with tempfile.TemporaryDirectory(prefix=".freqstudio_", dir=settings.output_directory) as staging:
            pending = Path(staging) / output.name
            _encode_processed_audio(processed, source, pending, settings.mp3_bitrate)
            check_cancelled()
            os.link(pending, output)
        report(100, "Completed")

    return output


def discover_audio_files(folder: str | Path, recursive: bool = False) -> list[Path]:
    root = Path(folder)
    iterator: Iterable[Path] = root.rglob("*") if recursive else root.glob("*")
    return sorted(
        (path for path in iterator if path.is_file() and path.suffix.lower() in SUPPORTED_INPUTS),
        key=lambda item: item.name.lower(),
    )

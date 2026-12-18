# Music Frequency Studio — Iron Crow

![Banner](frequency_studio/assets/banner.svg)

A Python desktop audio spectrum analyzer and batch reference-pitch converter. The current GUI is Persian; English documentation is provided here. [فارسی](README_FA.md).

## Features
- FFT spectrum, waveform, dominant spectral peak and spectral centroid.
- Batch pitch shifting using FFmpeg resampling and tempo compensation.
- WAV, FLAC, MP3, OGG and M4A output; common audio input formats.
- Local processing, background workers and cancellation between processing stages.

A target reference of 528 Hz does not turn music into a single 528 Hz tone. Pitch shifting can introduce artifacts; no health benefits are claimed. The dominant spectral peak is not an automatic tuning-reference detector.

## Run on Windows
Install 64-bit Python 3.11–3.13 and run `Install_and_Run.bat`. Subsequent launches use `Run.bat`. Installation requires internet; processing is local. Alternatively create a virtual environment, install `requirements.txt` and run `python app.py`.

## Tests
Run `python self_test.py`, `python -m unittest discover -s tests` and `python ui_self_test.py`. The latter requires Qt and uses offscreen rendering. Windows executable builds and GUI behavior require platform validation.

## Architecture
`app.py` initializes Qt; `main_window.py` manages the UI; `workers.py` handles background jobs; `audio_engine.py` decodes, analyzes, retunes and encodes audio. FFmpeg is supplied by imageio-ffmpeg; its separate licensing applies. Output metadata is copied from the source, so inspect it before sharing. Output publication uses hard links (requires a supporting filesystem such as NTFS).

## Credits
Concept, engineering direction and project ownership: Iron Crow. Coding and implementation assistance: OpenAI GPT / ChatGPT. Human Engineering × Artificial Intelligence.

MIT license applies to project code, not third-party dependencies or user audio.

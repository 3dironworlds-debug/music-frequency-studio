import tempfile
import unittest
from pathlib import Path
import numpy as np
import soundfile as sf
from frequency_studio.audio_engine import analyze_audio, retune_audio_file, ConversionSettings, ConversionCancelled

class Regression(unittest.TestCase):
    def test_silence(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/'silence.wav'
            sf.write(p, np.zeros(44100), 44100)
            a = analyze_audio(p)
            self.assertEqual(a.dominant_frequency, 0)
            self.assertEqual(a.peak_frequencies, [])
    def test_cancel(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/'tone.wav'
            sf.write(p, np.zeros(44100), 44100)
            with self.assertRaises(ConversionCancelled):
                retune_audio_file(p, ConversionSettings(440,528,'wav',Path(d)), is_cancelled=lambda: True)
            self.assertEqual(list(Path(d).glob('*.wav')), [p])
    def test_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/'tone.wav'
            sf.write(p, np.zeros(44100), 44100)
            s = ConversionSettings(440,440,'wav',Path(d))
            a = retune_audio_file(p,s)
            b = retune_audio_file(p,s)
            self.assertNotEqual(a,b)
            self.assertTrue(a.exists())
    def test_invalid_duration(self):
        with self.assertRaises(ValueError):
            analyze_audio('unused.wav', 0)

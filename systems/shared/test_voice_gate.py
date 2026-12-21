"""2026-12-20: Bella-pitched speech is refused, Andrew-pitched speech passes (synthetic voiced tones with harmonics)."""
import subprocess, sys, tempfile, unittest
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from systems.shared import voice_gate


def _voice(path, f0):
    sr = 16000; t = np.arange(int(sr * 6)) / sr
    env = (np.sin(2 * np.pi * 3 * t) > -0.3).astype(np.float32)          # syllable-like on/off
    x = sum(np.sin(2 * np.pi * f0 * k * t * (1 + 0.02 * np.sin(2 * np.pi * 0.5 * t))) / k for k in range(1, 6)) * 0.3 * env
    pcm = (x * 32767 / max(1e-6, np.abs(x).max()) * 0.6).astype('<i2').tobytes()
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 's16le', '-ar', str(sr), '-ac', '1', '-i', '-', str(path)], input=pcm, check=True)


class T(unittest.TestCase):
    def test_bella_refused_andrew_passes(self):
        with tempfile.TemporaryDirectory() as d:
            b, a = Path(d) / 'bella.wav', Path(d) / 'andrew.wav'
            _voice(b, 200); _voice(a, 125)
            self.assertIn('not Andrew', voice_gate.check_file(b) or '')
            self.assertIsNone(voice_gate.check_file(a))


if __name__ == '__main__':
    unittest.main()

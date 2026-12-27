"""Offline checks. No model download or GPU is needed."""
import contextlib
import io
import runpy
import shutil
import sys
import tempfile
import unittest
import wave
from pathlib import Path
from unittest.mock import Mock, patch

from scripts import clone_voice as voice


class NaturalReelTests(unittest.TestCase):
    def test_preview(self):
        with wave.open(str(voice.NATURAL / "Natural-Reel-5s.wav")) as wav:
            self.assertEqual(wav.getnframes(), 5 * wav.getframerate())
            self.assertEqual((wav.getnchannels(), wav.getframerate()), (1, 48000))

    @unittest.skipUnless(voice.find_ffmpeg(), "Needs FFmpeg")
    def test_mastering_with_stand_in_synthesis(self):
        def write_reference(**options):
            self.assertEqual(Path(options["ref_audio"]), voice.NATURAL / "source.wav")
            self.assertEqual(options["ref_text"], (voice.NATURAL / "transcript.txt").read_text().strip())
            shutil.copy(options["ref_audio"], Path(options["output_path"]) / (options["file_prefix"] + ".wav"))
            return True

        with tempfile.TemporaryDirectory() as tmp:
            module = Mock(generate_audio=write_reference)
            argv = ["clone_voice.py", "--text", "Test", "--out-dir", tmp, "--name", "intro"]
            with patch.dict(sys.modules, {"mlx_audio.tts.generate": module}), patch.object(sys, "argv", argv):
                self.assertEqual(voice.main(), 0)
            with wave.open(str(Path(tmp) / "intro.wav")) as wav:
                self.assertEqual(wav.getframerate(), 48000)
                self.assertGreater(wav.getnframes(), 0)
            self.assertGreater((Path(tmp) / "intro.m4a").stat().st_size, 100)

    def test_avatar_commands(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            image = base / "test.png"
            image.touch()
            for target, entry in [("real", "prep_media.py"), ("cartoon", "create_reel.py")]:
                (base / "scripts").mkdir(exist_ok=True)
                (base / "scripts" / entry).touch()
                for source in (["--sample"], ["--text", "New words"]):
                    argv = ["avatar_voice.py", target, str(image), "--out-dir", tmp,
                            "--project-dir", tmp, "--dry-run", *source]
                    with patch.object(sys, "argv", argv), contextlib.redirect_stdout(io.StringIO()) as log:
                        runpy.run_path(str(voice.BASE_DIR / "scripts/avatar_voice.py"))
                    output = log.getvalue()
                    self.assertIn(entry, output)
                    self.assertIn("--audio", output)
                    self.assertIn("Natural-Reel-5s.wav" if "--sample" in source else "narration.wav", output)


if __name__ == "__main__":
    unittest.main()

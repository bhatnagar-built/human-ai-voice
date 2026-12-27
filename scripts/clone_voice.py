#!/usr/bin/env python3
"""Generate Reel voiceovers for avatars and standalone narration using local Apple MLX."""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
NATURAL = BASE_DIR / "reference" / "natural-reel"
DEFAULT_OUT_DIR = BASE_DIR / "out"
DEFAULT_HF_HOME = BASE_DIR / ".cache" / "huggingface"
DEFAULT_MODEL = "mlx-community/Qwen3-TTS-12Hz-0.6B-Base-8bit"


def find_ffmpeg() -> str | None:
    """Locate ffmpeg binary across PATH and standard Homebrew locations."""
    found = shutil.which("ffmpeg")
    if found:
        return found
    for candidate in ("/opt/homebrew/bin/ffmpeg", "/usr/local/bin/ffmpeg"):
        if Path(candidate).exists():
            return candidate
    return None


def polish_audio(raw_wav: Path, final_wav: Path, final_m4a: Path) -> None:
    """Normalize loudness (-14 LUFS) and apply clean spoken-voice mastering."""
    ffmpeg = find_ffmpeg()
    if not ffmpeg:
        if raw_wav != final_wav:
            shutil.copy2(raw_wav, final_wav)
        return

    filt = (
        "atempo=0.955,highpass=f=70,equalizer=f=3100:t=q:w=1:g=1.2,"
        "loudnorm=I=-14:TP=-1.5:LRA=7"
    )
    subprocess.run(
        [
            ffmpeg, "-y", "-hide_banner", "-v", "warning",
            "-i", str(raw_wav),
            "-af", filt,
            "-ac", "1", "-ar", "48000", "-c:a", "pcm_s16le",
            str(final_wav),
        ],
        check=True,
    )
    subprocess.run(
        [
            ffmpeg, "-y", "-hide_banner", "-v", "warning",
            "-i", str(final_wav),
            "-c:a", "aac", "-b:a", "192k",
            str(final_m4a),
        ],
        check=True,
    )


def parse_args() -> argparse.Namespace:
    """Parse CLI arguments."""
    parser = argparse.ArgumentParser(
        description="Generate Natural Reel narration locally on Apple Silicon (MLX) for any Reel script."
    )
    src = parser.add_mutually_exclusive_group(required=True)
    src.add_argument("--text", help="Script text to speak")
    src.add_argument("--script-file", help="Path to a .txt script file")

    parser.add_argument(
        "--name",
        default="",
        help="Output filename slug (defaults to reel-YYYYMMDD-HHMMSS)",
    )
    parser.add_argument("--out-dir", default=str(DEFAULT_OUT_DIR), help="Output directory")
    parser.add_argument("--voice", choices=["natural-reel"], default="natural-reel")
    parser.add_argument("--model", default=DEFAULT_MODEL, help="HuggingFace MLX TTS model ID")
    parser.add_argument("--speed", type=float, default=1.0, help="Speech speed multiplier (e.g. 1.05)")
    parser.add_argument("--lang-code", default="english", help="Language code (default: english)")
    parser.add_argument("--no-polish", action="store_true", help="Skip ffmpeg studio mastering/M4A export")
    parser.add_argument("--verbose", action="store_true", help="Print generation metrics")
    return parser.parse_args()


def main() -> int:
    """Run local voice cloning and optional mastering."""
    args = parse_args()

    os.environ.setdefault("HF_HOME", str(DEFAULT_HF_HOME))
    os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
    os.environ.setdefault("COPYFILE_DISABLE", "1")

    if args.script_file:
        text = Path(args.script_file).read_text(encoding="utf-8").strip()
    else:
        text = (args.text or "").strip()

    if not text:
        print("Script text is empty.", file=sys.stderr)
        return 1

    ref_audio = NATURAL / "source.wav"
    ref_text = (NATURAL / "transcript.txt").read_text(encoding="utf-8").strip()
    if not ref_audio.is_file() or not ref_text:
        print("Incomplete Natural Reel reference.", file=sys.stderr)
        return 1

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    slug = args.name.strip() or f"reel-{datetime.now().strftime('%Y%m%d-%H%M%S')}"

    try:
        from mlx_audio.tts.generate import generate_audio
    except ImportError as exc:
        print(f"Cannot synthesize new speech with MLX: {exc}", file=sys.stderr)
        return 1

    if Path(slug).name != slug or slug in (".", ".."):
        print("Use a filename without directories for --name.", file=sys.stderr)
        return 2
    raw_prefix = f"{slug}-raw" if not args.no_polish else slug
    if any((out_dir / f"{raw_prefix}{suffix}.wav").exists() for suffix in ("", "_000")):
        print("Existing raw audio. Use a fresh --name.", file=sys.stderr)
        return 1
    ok = generate_audio(
        text=text,
        model=args.model,
        ref_audio=str(ref_audio),
        ref_text=ref_text,
        lang_code=args.lang_code,
        speed=args.speed,
        output_path=str(out_dir),
        file_prefix=raw_prefix,
        audio_format="wav",
        join_audio=True,
        verbose=args.verbose,
    )
    if ok is False:
        print("Voice generation produced no audio.", file=sys.stderr)
        return 1

    raw_wav = out_dir / f"{raw_prefix}.wav"
    if not raw_wav.is_file():
        raw_wav = out_dir / f"{raw_prefix}_000.wav"
    if not raw_wav.is_file() or raw_wav.stat().st_size <= 44:
        print("Missing or empty audio output.", file=sys.stderr)
        return 1

    if args.no_polish:
        print(f"Generated: {raw_wav}")
        return 0

    final_wav = out_dir / f"{slug}.wav"
    final_m4a = out_dir / f"{slug}.m4a"
    polish_audio(raw_wav, final_wav, final_m4a)
    raw_wav.unlink(missing_ok=True)

    print(f"Generated WAV: {final_wav}")
    if final_m4a.exists():
        print(f"Generated M4A: {final_m4a}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

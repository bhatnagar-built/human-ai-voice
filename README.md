# Human AI Voice

Turn a short script into a conversational voiceover for a Reel or talking avatar. **Natural Reel** is the default synthetic voice. This project produces audio locally on Apple Silicon.

[Listen to the five-second WAV](https://github.com/bhatnagar-built/human-ai-voice/raw/refs/heads/main/reference/natural-reel/Natural-Reel-5s.wav) · [Read the transcript](reference/natural-reel/transcript.txt)

> Stop letting AI fake stats in your Reel. Most video tools don't read your code.

The preview is a fixed, mastered clip. New lines use Qwen3-TTS with an unprocessed AI speech excerpt and its matching transcript. Delivery and duration vary with the script. The original provider voice ID is unknown.

## Generate your first voiceover

Use an Apple Silicon Mac with Metal, Python 3.11 and FFmpeg. Install FFmpeg with `brew install ffmpeg` if needed. The first synthesis downloads the model weights from Hugging Face.

```sh
git clone https://github.com/bhatnagar-built/human-ai-voice.git
cd human-ai-voice
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python scripts/clone_voice.py --name intro --text "I built this app because I kept forgetting what I ate."
```

Import `out/intro.wav` into your video editor or use `out/intro.m4a` for a smaller file. For longer narration, replace `--text "..."` with `--script-file script.txt`. Use a new output name for each take.

## Match speech to an avatar

Generate the audio first. Use the finished WAV for both lip sync and captions. Changing the timing after animation can shift mouth movements away from the words.

The optional adapter requires a separate renderer and its dependencies. Point `--project-dir` at the project containing the indicated script. Remove `--dry-run` to execute.

```sh
python scripts/avatar_voice.py real portrait.jpg --project-dir ../"AI Avatar (Real)" --sample --out-dir out/portrait --dry-run
python scripts/avatar_voice.py cartoon avatar.png --project-dir ../"Cartoon Avatar" --text "Here's how I made this." --out-dir out/cartoon --dry-run
```

- **Real** calls `scripts/prep_media.py` with `--photos`, `--audio` and `--out-dir`. Rendering is a separate step.
- **Cartoon** calls `scripts/create_reel.py` with `--avatar`, `--audio` and `--out-dir`.
- **Other editors** can import the WAV directly. No avatar software is required for standalone narration.

## Audio settings

The reference is mono 24 kHz speech. The FFmpeg pass applies 0.955× tempo, a 70 Hz high-pass filter, a 1.2 dB boost at 3.1 kHz and a −14 LUFS target with a −1.5 dB true peak ceiling. It exports a mono 48 kHz WAV and AAC in M4A. Without FFmpeg you get an unmastered WAV. Use `--no-polish` to skip processing.

The bundled reference is synthetic. Keep personal recordings, credentials and generated outputs out of public commits. Only use images and voices you have permission to use. Label synthetic presenters when sharing.

Run `python -m unittest -v` for offline preview, mastering and adapter checks. The tests use a stand-in for synthesis and do not render video.

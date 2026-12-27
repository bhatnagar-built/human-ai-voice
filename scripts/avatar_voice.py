"""Feed Natural Reel narration to either sibling avatar project."""
import argparse
from pathlib import Path
import subprocess
import sys

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("target", choices=["real", "cartoon"])
parser.add_argument("image", type=Path, help="Real portrait or pre-styled cartoon")
parser.add_argument("--out-dir", type=Path, required=True)
group = parser.add_mutually_exclusive_group(required=True)
group.add_argument("--sample", action="store_true", help="Use the approved five-second WAV")
group.add_argument("--text")
group.add_argument("--script-file", type=Path)
parser.add_argument("--project-dir", type=Path, help="Path to the external avatar project")
parser.add_argument("--dry-run", action="store_true")
args = parser.parse_args()
if not args.image.is_file():
    parser.error("Image file missing")
dest = args.out_dir.resolve()
real = args.target == "real"
project = root.parent / ("AI Avatar (Real)" if real else "Cartoon Avatar")
if args.project_dir:
    project = args.project_dir.resolve()
entry = project / "scripts" / ("prep_media.py" if real else "create_reel.py")
if not entry.is_file():
    parser.error(f"Missing {entry}")
python = project / ".venv/bin/python"
audio = root / "reference/natural-reel/Natural-Reel-5s.wav"
def run(cmd):
    if args.dry_run:
        import shlex
        print(shlex.join(map(str, cmd)))
    else:
        subprocess.run(cmd, check=True)

if not args.sample:
    source = ["--script-file", args.script_file.resolve()] if args.script_file else ["--text", args.text]
    audio = dest / "narration.wav"
    run([sys.executable, root / "scripts/clone_voice.py",
         "--voice", "natural-reel", "--out-dir", dest, "--name", "narration", *source])
run([python if python.exists() else sys.executable, entry,
     "--photos" if real else "--avatar", args.image.resolve(),
     "--audio", audio, "--out-dir", dest])

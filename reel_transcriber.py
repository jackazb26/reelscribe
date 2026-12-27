#!/usr/bin/env python3
"""
Download a public Facebook reel (or other public video URL) and transcribe it
locally with faster-whisper. No API keys, no usage caps.

Usage:
    python reel_transcriber.py "https://www.facebook.com/reel/1234567890"
    python reel_transcriber.py URL --model medium --language en --output my_transcripts

Outputs (in a new folder per run):
    <name>.txt  plain transcript
    <name>.srt  timestamped subtitles

Requirements:
    pip install -U yt-dlp faster-whisper
"""

import argparse
import datetime as dt
import pathlib
import subprocess
import sys


def format_timestamp(seconds: float, sep: str = ",") -> str:
    """Convert seconds to HH:MM:SS,mmm (SRT) or HH:MM:SS.mmm (VTT)."""
    total_ms = int(round(seconds * 1000))
    hours, total_ms = divmod(total_ms, 3_600_000)
    minutes, total_ms = divmod(total_ms, 60_000)
    secs, millis = divmod(total_ms, 1_000)
    return f"{hours:02}:{minutes:02}:{secs:02}{sep}{millis:03}"


def download_video(url: str, workdir: pathlib.Path) -> pathlib.Path:
    """Download the video with yt-dlp and return the path to the saved file."""
    template = str(workdir / "reel.%(ext)s")
    cmd = [
        sys.executable, "-m", "yt_dlp",
        "--no-playlist",
        "-f", "best[ext=mp4]/best",
        "-o", template,
        url,
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        print("Download failed. yt-dlp said:\n")
        print(result.stderr[-2000:])
        print("\nTip: make sure the reel is public, then try: "
              "python -m pip install -U yt-dlp")
        sys.exit(1)

    matches = sorted(workdir.glob("reel.*"))
    if not matches:
        sys.exit("Download reported success but no file was found.")
    return matches[0]


def transcribe(video_path: pathlib.Path, model_name: str, language: str | None):
    """Run faster-whisper on the video file (it decodes the audio itself)."""
    from faster_whisper import WhisperModel

    print(f"Loading Whisper model '{model_name}' (first run downloads it)...")
    model = WhisperModel(model_name, device="auto", compute_type="int8")

    print("Transcribing...")
    segments_iter, info = model.transcribe(
        str(video_path),
        language=language,       # None = auto-detect
        vad_filter=True,         # skip long silences
        beam_size=5,
    )
    segments = list(segments_iter)
    print(f"Detected language: {info.language} "
          f"(confidence {info.language_probability:.2f}), "
          f"{len(segments)} segments.")
    return segments


def write_outputs(segments, out_dir: pathlib.Path, base: str = "reel") -> None:
    txt_path = out_dir / f"{base}.txt"
    srt_path = out_dir / f"{base}.srt"

    with txt_path.open("w", encoding="utf-8") as txt, \
         srt_path.open("w", encoding="utf-8") as srt:
        for i, seg in enumerate(segments, start=1):
            text = seg.text.strip()
            txt.write(text + "\n")
            srt.write(f"{i}\n")
            srt.write(f"{format_timestamp(seg.start)} --> {format_timestamp(seg.end)}\n")
            srt.write(text + "\n\n")

    print(f"Saved:\n  {txt_path}\n  {srt_path}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Transcribe a public Facebook reel from its URL.")
    parser.add_argument("url", help="Public Facebook reel or video URL")
    parser.add_argument("--model", default="small",
                        help="Whisper model size: tiny, base, small, medium, large-v3 (default: small)")
    parser.add_argument("--language", default=None,
                        help="Language code such as en or es. Leave out to auto-detect.")
    parser.add_argument("--output", default="transcripts",
                        help="Folder to save results in (default: ./transcripts)")
    args = parser.parse_args()

    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    run_dir = pathlib.Path(args.output) / stamp
    run_dir.mkdir(parents=True, exist_ok=True)

    print(f"Downloading: {args.url}")
    video_path = download_video(args.url, run_dir)
    print(f"Downloaded: {video_path.name}")

    segments = transcribe(video_path, args.model, args.language)
    write_outputs(segments, run_dir)


if __name__ == "__main__":
    main()

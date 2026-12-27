# ReelScribe

Free, open-source video transcriber. Downloads a public video or reel and transcribes it locally with Whisper (faster-whisper). Nothing is sent to a cloud service.

## Setup (already done)
    python -m pip install -r requirements.txt

## Usage
    python reel_transcriber.py "https://www.facebook.com/reel/1234567890"

Options:
- --model tiny|base|small|medium|large-v3   (default: small; larger is more accurate and slower)
- --language en                              (skip auto-detect; e.g. es)
- --output some_folder                       (default: ./transcripts)

Each run creates a new folder with a .txt transcript and an .srt subtitle file. The first run downloads the Whisper model.

## Troubleshooting
If the download fails, the reel may be private or yt-dlp may be out of date. Update with:
    python -m pip install -U yt-dlp

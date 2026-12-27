# Dev notes (for future sessions working on ReelScribe)

This is a public GitHub repo: https://github.com/jackazb26/reelscribe
It's an ongoing, incrementally-improved tool. Each small improvement should be a
commit, so the GitHub history shows steady progress.

## After making any change

```powershell
cd C:\Projects\ReelScribe
git add -A
git commit -m "<short, specific message about what changed>"
git push
```

Use clear commit messages ("add --language flag", "handle private-reel error",
"switch to faster-whisper small model") — the commit log is a visible record of
progress, so make it read well.

## Hard rules

- **NEVER commit the `transcripts/` folder.** It holds personal/other-people's
  video transcripts and is intentionally gitignored. Don't remove it from
  `.gitignore`, and don't `git add -f` anything under it.
- **No secrets, no API keys, no local absolute paths** in committed files.
  This tool runs fully local (Whisper / faster-whisper) and needs no keys —
  keep it that way.
- Keep the README accurate to what the tool actually does right now.

## What this tool is

A free, local video/reel transcriber (Whisper via faster-whisper). Downloads a
public video with yt-dlp and transcribes it on-device — nothing goes to a cloud
service. Built as a no-cost alternative to paid transcription tools, polished a
little at a time.

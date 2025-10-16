# YouTube Transcript Downloader

A simple tool to download YouTube video transcripts using the YouTube Transcript API.

## Features

- Download transcripts from any YouTube video with available captions
- Support for multiple languages
- Export transcripts in various formats:
  - Plain text
  - Text with timestamps
  - SRT subtitle format
  - JSON (raw data)
- List available transcript languages for any video
- Extract video IDs from various YouTube URL formats
- Simple command-line interface

## Installation

1. Install Python 3.6 or higher
2. Install dependencies:

```bash
pip install -r requirements.txt
```

## Usage

### Command Line Interface

**Basic usage:**
```bash
python transcript_downloader.py <video_id_or_url>
```

**Examples:**
```bash
# Download transcript using video ID
python transcript_downloader.py dQw4w9WgXcQ

# Download transcript from full YouTube URL
python transcript_downloader.py "https://www.youtube.com/watch?v=dQw4w9WgXcQ"

# Download transcript from short URL
python transcript_downloader.py "https://youtu.be/dQw4w9WgXcQ"

# List available transcript languages
python transcript_downloader.py dQw4w9WgXcQ --list-languages

# Download transcript in SRT format
python transcript_downloader.py dQw4w9WgXcQ --format srt

# Download transcript with timestamps
python transcript_downloader.py dQw4w9WgXcQ --format text-ts

# Download transcript in JSON format
python transcript_downloader.py dQw4w9WgXcQ --format json

# Download transcript in specific language
python transcript_downloader.py dQw4w9WgXcQ --language es

# Specify custom output filename
python transcript_downloader.py dQw4w9WgXcQ --output my_transcript.txt
```

**Available options:**
- `--format <format>` - Output format: text, text-ts, srt, json (default: text)
- `--language <code>` - Language code (e.g., en, es, fr, de)
- `--list-languages` - List all available transcript languages for the video
- `--output <filename>` - Custom output filename

### Python API

You can also use the tool programmatically in your Python scripts:

```python
from transcript_downloader import TranscriptDownloader

# Initialize downloader
downloader = TranscriptDownloader()

# Extract video ID from URL
video_id = downloader.extract_video_id("https://www.youtube.com/watch?v=dQw4w9WgXcQ")

# Download transcript
transcript = downloader.get_transcript(video_id)

# Format as plain text
text = downloader.format_as_text(transcript)
print(text)

# Format as SRT
srt = downloader.format_as_srt(transcript)

# Save to file
file_path = downloader.save_transcript(text, "my_transcript.txt")
print(f"Saved to: {file_path}")

# List available languages
available = downloader.list_available_transcripts(video_id)
print("Manual transcripts:", available['manual'])
print("Generated transcripts:", available['generated'])
```

See `example_usage.py` for more examples.

## Output

Transcripts are saved to the `transcripts/` directory by default. The directory will be created automatically if it doesn't exist.

## Supported URL Formats

- `https://www.youtube.com/watch?v=VIDEO_ID`
- `https://youtu.be/VIDEO_ID`
- `https://www.youtube.com/embed/VIDEO_ID`
- `VIDEO_ID` (direct video ID)

## Limitations

- Only works with videos that have captions/transcripts enabled
- Requires an active internet connection
- Some videos may not have transcripts available in all languages

## Requirements

- Python 3.6+
- youtube-transcript-api==0.6.2

## License

This project is open source and available for educational purposes.

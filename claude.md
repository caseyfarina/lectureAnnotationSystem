# YouTube Transcript Downloader - Project Log

## Project Overview
A tool to download YouTube video transcripts using the YouTube Transcript API, with automated weekly lecture fetching capabilities.

## Development History

### Session 1 - October 16, 2025

#### Initial Setup
- Created Python-based YouTube transcript downloader
- Implemented core `TranscriptDownloader` class with the following features:
  - Video ID extraction from various YouTube URL formats
  - Transcript fetching with language selection
  - Multiple output formats (text, text with timestamps, SRT, JSON)
  - Video title fetching for automatic filename generation
  - List available transcript languages

#### Core Features Implemented
1. **transcript_downloader.py**
   - Extract video IDs from URLs or use direct video IDs
   - Download transcripts in multiple formats:
     - Plain text
     - Text with timestamps `[MM:SS]`
     - SRT subtitle format
     - JSON raw data
   - Automatic video title fetching for filenames
   - Language selection support
   - Clean filename generation (removes invalid characters)

2. **Command Line Interface**
   - Basic usage: `python transcript_downloader.py <video_id_or_url>`
   - Options:
     - `--format <format>`: Output format (text, text-ts, srt, json)
     - `--language <code>`: Language code (en, es, fr, etc.)
     - `--list-languages`: List available transcripts
     - `--output <filename>`: Custom output filename

#### API Updates
- Upgraded from `youtube-transcript-api==0.6.2` to `>=1.2.3`
- Updated code to work with new API structure:
  - Changed from `YouTubeTranscriptApi.get_transcript()` to `YouTubeTranscriptApi().fetch()`
  - Changed from `YouTubeTranscriptApi.list_transcripts()` to `YouTubeTranscriptApi().list()`
  - Updated to handle new `FetchedTranscript` and `FetchedTranscriptSnippet` objects
  - Converted snippet objects to dictionaries for backward compatibility

#### Bug Fixes
- Fixed encoding issues with Windows console (removed Unicode checkmark character)
- Updated API method calls for compatibility with latest library version
- Added proper conversion from new API object types to dictionaries

#### Automated Weekly Lecture Fetching
3. **fetch_weekly_lectures.py**
   - Created automated script to fetch recent livestreams from YouTube channel
   - Features:
     - Scrapes channel's `/streams` page
     - Parses `ytInitialData` JSON from page HTML
     - Filters videos by date (default: last 6 days)
     - Multiple date detection methods:
       - Relative date parsing ("2 days ago", "1 week ago")
       - Title-based date extraction (e.g., "10132025" format)
     - Batch downloads transcripts for all recent streams
     - Integrates with existing `TranscriptDownloader` class

   - Usage: `python fetch_weekly_lectures.py <channel_url> [--days <number>] [--format <format>]`
   - Example: `python fetch_weekly_lectures.py "https://www.youtube.com/@CaseyFarinaGCC/streams" --days 6`

#### Testing Results
Successfully tested with Casey Farina GCC channel:
- Found and downloaded 6 recent lectures (2 each for AVC 185, AVC 200, AVC 240)
- All transcripts saved with timestamps
- Files named automatically based on video titles
- Date filtering worked correctly (last 6 days)

#### Chapter Generation with Claude AI
4. **generate_chapters.py**
   - AI-powered chapter timestamp generation using Claude Sonnet 4
   - Features:
     - Loads API key from `API_KEYS.txt` file
     - Integrates `transcript_compressor.py` for token optimization
     - Intelligent chapter detection (5-15 chapters per video)
     - Multiple output formats (YouTube, JSON, Markdown)
     - Privacy protection: Never includes student names
     - Full video coverage (analyzes complete transcript)

5. **transcript_compressor.py**
   - Reduces transcript size before sending to Claude API
   - Compression techniques:
     - Removes filler words (um, uh, like, you know, etc.)
     - Removes music/sound tags ([Music], [Applause])
     - Removes stuttering/repeated words
     - Condenses repetitive filler phrases
     - Removes extra whitespace
     - Skips empty content lines
   - Achieves ~5-6% compression while preserving all meaningful content
   - Preserves timestamps throughout

6. **post_chapters_to_youtube.py**
   - Posts generated chapters as comments on YouTube videos
   - Uses OAuth 2.0 authentication (Google Cloud)
   - Features:
     - Auto-finds OAuth credentials file
     - Saves token for reuse (no re-authentication needed)
     - Formats comments with chapter header
     - Provides comment ID for pinning

7. **process_weekly_lectures.py** (Batch Processor)
   - Complete automated workflow for weekly lectures
   - Steps:
     1. Fetches recent livestreams (6 lectures)
     2. Generates chapters for all videos
     3. Shows all chapters for review in terminal
     4. Prompts: "Post these chapters to YouTube? (yes/no/edit)"
     5. Posts to YouTube if approved
   - Features:
     - Rate limiting (15 sec delay between API calls)
     - Robust filename matching (handles title variations)
     - Error handling (skips failed videos, continues processing)
     - Summary report of successful/failed posts

#### Privacy & Security
- Student names never included in chapter titles
- Student feedback sections labeled generically
- OAuth credentials stored securely
- API keys in `API_KEYS.txt` (added to .gitignore)
- Token file cached locally for convenience

#### Cost Analysis
- Claude Sonnet 4 pricing: $3/M input tokens, $15/M output tokens
- Per lecture: ~$0.08 (8 cents)
- Per week (6 lectures): ~$0.46
- Per month (24 lectures): ~$1.84
- Per semester (120 lectures): ~$9.20
- Well within free API quota limits

#### Dependencies
```
youtube-transcript-api>=1.2.3
requests
beautifulsoup4
python-dateutil
anthropic
google-auth-oauthlib
google-auth-httplib2
google-api-python-client
```

## Project Structure
```
YoutubeTranscriptDownloader/
├── transcript_downloader.py          # Core transcript downloader
├── fetch_weekly_lectures.py          # Automated weekly lecture fetcher
├── generate_chapters.py              # AI chapter generation (Claude)
├── transcript_compressor.py          # Transcript compression utilities
├── post_chapters_to_youtube.py       # YouTube comment posting
├── process_weekly_lectures.py        # Complete batch workflow
├── cost_calculator.py                # API cost calculator
├── example_usage.py                  # Python API usage examples
├── requirements.txt                  # Project dependencies
├── README.md                         # User documentation
├── youtube_api_notes.md              # YouTube API setup guide
├── .gitignore                        # Git ignore rules
├── claude.md                         # This project log
├── API_KEYS.txt                      # API keys (not in git)
├── client_secret_*.json              # OAuth credentials (not in git)
├── token.pickle                      # Cached auth token (not in git)
└── transcripts/                      # Output directory
    ├── AVC 185 10132025.txt
    ├── AVC 185 10132025_chapters.txt
    ├── AVC 185 10152025.txt
    ├── AVC 185 10152025_chapters.txt
    ├── AVC 200 10132025.txt
    ├── AVC 200 10132025_chapters.txt
    ├── AVC 200 10152025.txt
    ├── AVC 200 10152025_chapters.txt
    ├── AVC 240 10132025.txt
    ├── AVC 240 10132025_chapters.txt
    ├── AVC 240 10152025.txt
    └── AVC 240 10152025_chapters.txt
```

## Complete Workflows

### Workflow 1: Single Video (Manual)
```bash
# 1. Download transcript
python transcript_downloader.py "https://www.youtube.com/watch?v=pHSZC90KT8c" --format text-ts

# 2. Generate chapters
python generate_chapters.py "transcripts/AVC 185 10132025.txt" --max-chapters 15

# 3. Post to YouTube
python post_chapters_to_youtube.py pHSZC90KT8c "transcripts/AVC 185 10132025_chapters.txt"
```

### Workflow 2: Weekly Batch (Automated)
```bash
# Complete workflow: Fetch → Generate → Review → Post
python process_weekly_lectures.py "https://www.youtube.com/@CaseyFarinaGCC/streams" --days 6

# This will:
# 1. Fetch 6 recent lectures from channel
# 2. Generate chapters for all (with 15 sec delays)
# 3. Show all chapters for review
# 4. Prompt: "Post these chapters to YouTube? (yes/no/edit)"
# 5. Post all chapters if approved
```

### Workflow 3: Just Fetch Transcripts
```bash
# Fetch transcripts only (no chapters)
python fetch_weekly_lectures.py "https://www.youtube.com/@CaseyFarinaGCC/streams" --days 6
```

## Setup Requirements

### 1. Claude API
- Get API key from: https://console.anthropic.com/
- Add to `API_KEYS.txt`: `Claude API Key = sk-ant-...`

### 2. YouTube API (for posting comments)
- Create project: https://console.cloud.google.com/
- Enable YouTube Data API v3
- Create OAuth 2.0 credentials
- Download JSON as `client_secret_*.json`
- Add yourself as test user in OAuth consent screen
- First run opens browser for authorization
- Token saved in `token.pickle` for reuse

## Implemented Features
✅ Transcript downloading with timestamps
✅ Weekly lecture batch fetching
✅ AI-powered chapter generation
✅ Transcript compression (5-6% reduction)
✅ Privacy protection (no student names)
✅ YouTube comment posting
✅ Complete batch processor with review
✅ Rate limiting for API calls
✅ OAuth authentication caching
✅ Multiple output formats
✅ Cost tracking and analysis

## Future Enhancements
- Scheduled task automation (Windows Task Scheduler)
- Update video descriptions instead of comments
- Email notifications for new lectures
- Duplicate detection
- Web dashboard interface

## Notes
- Transcripts must be available on the video (not all videos have them)
- Works with auto-generated and manual transcripts
- Requires active internet connection
- Some videos may not have transcripts in all languages
- YouTube's page structure may change, requiring updates to the scraping logic

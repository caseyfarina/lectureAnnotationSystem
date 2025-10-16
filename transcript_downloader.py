#!/usr/bin/env python3
"""
YouTube Transcript Downloader
A tool to download transcripts from YouTube videos.
"""

import sys
import json
import re
import requests
from pathlib import Path
from typing import Optional, List, Dict
from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api._errors import (
    TranscriptsDisabled,
    NoTranscriptFound,
    VideoUnavailable,
)


class TranscriptDownloader:
    """Handles downloading and formatting YouTube transcripts."""

    @staticmethod
    def extract_video_id(url_or_id: str) -> str:
        """
        Extract video ID from YouTube URL or return the ID if already provided.

        Args:
            url_or_id: YouTube URL or video ID

        Returns:
            Video ID string
        """
        # Pattern for various YouTube URL formats
        patterns = [
            r'(?:youtube\.com\/watch\?v=|youtu\.be\/|youtube\.com\/embed\/)([^&\n?#]+)',
            r'^([a-zA-Z0-9_-]{11})$'  # Direct video ID
        ]

        for pattern in patterns:
            match = re.search(pattern, url_or_id)
            if match:
                return match.group(1)

        raise ValueError(f"Could not extract video ID from: {url_or_id}")

    @staticmethod
    def get_video_title(video_id: str) -> str:
        """
        Fetch the title of a YouTube video.

        Args:
            video_id: YouTube video ID

        Returns:
            Video title string
        """
        try:
            url = f"https://www.youtube.com/watch?v={video_id}"
            response = requests.get(url, timeout=10)
            response.raise_for_status()

            # Extract title from HTML
            match = re.search(r'<title>(.+?)</title>', response.text)
            if match:
                title = match.group(1)
                # Remove " - YouTube" suffix
                title = re.sub(r'\s*-\s*YouTube\s*$', '', title)
                # Clean up title for use as filename
                title = re.sub(r'[<>:"/\\|?*]', '', title)
                title = title.strip()
                return title

            return f"video_{video_id}"
        except Exception as e:
            print(f"Warning: Could not fetch video title: {str(e)}")
            return f"video_{video_id}"

    @staticmethod
    def get_transcript(video_id: str, languages: Optional[List[str]] = None) -> List[Dict]:
        """
        Fetch transcript for a YouTube video.

        Args:
            video_id: YouTube video ID
            languages: List of language codes to try (e.g., ['en', 'es'])

        Returns:
            List of transcript segments as dictionaries
        """
        try:
            if languages:
                fetched = YouTubeTranscriptApi().fetch(video_id, languages=languages)
            else:
                fetched = YouTubeTranscriptApi().fetch(video_id)

            # Convert FetchedTranscriptSnippet objects to dictionaries
            transcript = []
            for snippet in fetched.snippets:
                transcript.append({
                    'text': snippet.text,
                    'start': snippet.start,
                    'duration': snippet.duration
                })
            return transcript
        except TranscriptsDisabled:
            raise Exception(f"Transcripts are disabled for video: {video_id}")
        except NoTranscriptFound:
            raise Exception(f"No transcript found for video: {video_id}")
        except VideoUnavailable:
            raise Exception(f"Video unavailable: {video_id}")

    @staticmethod
    def list_available_transcripts(video_id: str) -> Dict:
        """
        List all available transcripts for a video.

        Args:
            video_id: YouTube video ID

        Returns:
            Dictionary with transcript information
        """
        try:
            transcript_list = YouTubeTranscriptApi().list(video_id)

            available = {
                'manual': [],
                'generated': []
            }

            for transcript in transcript_list:
                info = {
                    'language': transcript.language,
                    'language_code': transcript.language_code,
                }

                if transcript.is_generated:
                    available['generated'].append(info)
                else:
                    available['manual'].append(info)

            return available
        except Exception as e:
            raise Exception(f"Error listing transcripts: {str(e)}")

    @staticmethod
    def format_as_text(transcript: List[Dict]) -> str:
        """
        Format transcript as plain text.

        Args:
            transcript: List of transcript segments

        Returns:
            Formatted text string
        """
        return '\n'.join([segment['text'] for segment in transcript])

    @staticmethod
    def format_as_text_with_timestamps(transcript: List[Dict]) -> str:
        """
        Format transcript with timestamps.

        Args:
            transcript: List of transcript segments

        Returns:
            Formatted text with timestamps
        """
        lines = []
        for segment in transcript:
            timestamp = TranscriptDownloader._format_timestamp(segment['start'])
            lines.append(f"[{timestamp}] {segment['text']}")
        return '\n'.join(lines)

    @staticmethod
    def format_as_srt(transcript: List[Dict]) -> str:
        """
        Format transcript as SRT subtitle format.

        Args:
            transcript: List of transcript segments

        Returns:
            SRT formatted string
        """
        srt_lines = []
        for i, segment in enumerate(transcript, 1):
            start = TranscriptDownloader._format_srt_timestamp(segment['start'])
            end = TranscriptDownloader._format_srt_timestamp(
                segment['start'] + segment['duration']
            )
            srt_lines.append(f"{i}")
            srt_lines.append(f"{start} --> {end}")
            srt_lines.append(segment['text'])
            srt_lines.append("")  # Empty line between subtitles
        return '\n'.join(srt_lines)

    @staticmethod
    def _format_timestamp(seconds: float) -> str:
        """Format seconds as MM:SS or HH:MM:SS."""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)

        if hours > 0:
            return f"{hours:02d}:{minutes:02d}:{secs:02d}"
        return f"{minutes:02d}:{secs:02d}"

    @staticmethod
    def _format_srt_timestamp(seconds: float) -> str:
        """Format seconds as SRT timestamp (HH:MM:SS,mmm)."""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        millis = int((seconds % 1) * 1000)

        return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"

    @staticmethod
    def save_transcript(
        content: str,
        filename: str,
        output_dir: Optional[str] = None
    ) -> Path:
        """
        Save transcript to file.

        Args:
            content: Transcript content
            filename: Output filename
            output_dir: Output directory (default: ./transcripts)

        Returns:
            Path to saved file
        """
        if output_dir is None:
            output_dir = "transcripts"

        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)

        file_path = output_path / filename
        file_path.write_text(content, encoding='utf-8')

        return file_path


def main():
    """Main CLI entry point."""
    if len(sys.argv) < 2:
        print("Usage: python transcript_downloader.py <video_id_or_url> [options]")
        print("\nOptions:")
        print("  --format <format>    Output format: text, text-ts, srt, json (default: text)")
        print("  --language <code>    Language code (e.g., en, es, fr)")
        print("  --list-languages     List available transcript languages")
        print("  --output <filename>  Output filename (default: auto-generated)")
        print("\nExamples:")
        print("  python transcript_downloader.py dQw4w9WgXcQ")
        print("  python transcript_downloader.py https://www.youtube.com/watch?v=dQw4w9WgXcQ")
        print("  python transcript_downloader.py dQw4w9WgXcQ --format srt --language en")
        print("  python transcript_downloader.py dQw4w9WgXcQ --list-languages")
        sys.exit(1)

    downloader = TranscriptDownloader()

    try:
        # Extract video ID
        video_id = downloader.extract_video_id(sys.argv[1])

        # Parse arguments
        args = sys.argv[2:]
        output_format = 'text'
        language = None
        list_languages = False
        output_filename = None

        i = 0
        while i < len(args):
            if args[i] == '--format' and i + 1 < len(args):
                output_format = args[i + 1]
                i += 2
            elif args[i] == '--language' and i + 1 < len(args):
                language = args[i + 1]
                i += 2
            elif args[i] == '--list-languages':
                list_languages = True
                i += 1
            elif args[i] == '--output' and i + 1 < len(args):
                output_filename = args[i + 1]
                i += 2
            else:
                i += 1

        # List available languages if requested
        if list_languages:
            print(f"\nFetching available transcripts for video: {video_id}")
            available = downloader.list_available_transcripts(video_id)

            print("\n=== Manual Transcripts ===")
            if available['manual']:
                for transcript in available['manual']:
                    print(f"  {transcript['language_code']}: {transcript['language']}")
            else:
                print("  None")

            print("\n=== Generated Transcripts ===")
            if available['generated']:
                for transcript in available['generated']:
                    print(f"  {transcript['language_code']}: {transcript['language']}")
            else:
                print("  None")

            return

        # Download transcript
        print(f"Downloading transcript for video: {video_id}")
        languages = [language] if language else None
        transcript = downloader.get_transcript(video_id, languages)

        # Format transcript
        if output_format == 'json':
            content = json.dumps(transcript, indent=2, ensure_ascii=False)
            extension = 'json'
        elif output_format == 'srt':
            content = downloader.format_as_srt(transcript)
            extension = 'srt'
        elif output_format == 'text-ts':
            content = downloader.format_as_text_with_timestamps(transcript)
            extension = 'txt'
        else:  # text
            content = downloader.format_as_text(transcript)
            extension = 'txt'

        # Save transcript
        if output_filename is None:
            # Fetch video title and use it as filename
            print("Fetching video title...")
            video_title = downloader.get_video_title(video_id)
            output_filename = f"{video_title}.{extension}"

        file_path = downloader.save_transcript(content, output_filename)

        print(f"[SUCCESS] Transcript saved to: {file_path}")
        print(f"  Format: {output_format}")
        print(f"  Segments: {len(transcript)}")

    except Exception as e:
        print(f"Error: {str(e)}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()

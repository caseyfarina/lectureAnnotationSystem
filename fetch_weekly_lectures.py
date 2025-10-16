#!/usr/bin/env python3
"""
Fetch Weekly Lectures
Automatically downloads transcripts from recent livestreams on a YouTube channel.
"""

import sys
import re
import json
import requests
from datetime import datetime, timedelta
from bs4 import BeautifulSoup
from transcript_downloader import TranscriptDownloader


class ChannelStreamFetcher:
    """Fetches recent livestream videos from a YouTube channel."""

    def __init__(self, channel_url: str):
        """
        Initialize the fetcher.

        Args:
            channel_url: YouTube channel URL (e.g., https://www.youtube.com/@username)
        """
        self.channel_url = channel_url
        self.downloader = TranscriptDownloader()

    def extract_channel_id(self) -> str:
        """
        Extract channel ID or handle from the channel URL.

        Returns:
            Channel identifier
        """
        # Extract @handle or channel ID
        match = re.search(r'@([^/]+)|channel/([^/]+)', self.channel_url)
        if match:
            return match.group(1) or match.group(2)
        raise ValueError(f"Could not extract channel ID from: {self.channel_url}")

    def fetch_recent_streams(self, days_back: int = 6) -> list:
        """
        Fetch recent livestreams from the channel.

        Args:
            days_back: Number of days to look back for streams

        Returns:
            List of video dictionaries with video_id, title, and published_date
        """
        try:
            # Construct the streams page URL
            streams_url = f"{self.channel_url}/streams"

            print(f"Fetching streams from: {streams_url}")

            # Fetch the page
            response = requests.get(streams_url, timeout=30)
            response.raise_for_status()

            # Parse the page to extract video data from ytInitialData
            html = response.text

            # Find ytInitialData JSON
            match = re.search(r'var ytInitialData = ({.+?});', html)
            if not match:
                print("Warning: Could not find ytInitialData in page")
                return []

            data = json.loads(match.group(1))

            # Navigate through the JSON structure to find videos
            videos = []
            cutoff_date = datetime.now() - timedelta(days=days_back)

            # Try to find the richItemRenderer items
            try:
                tabs = data['contents']['twoColumnBrowseResultsRenderer']['tabs']

                for tab in tabs:
                    if 'tabRenderer' in tab:
                        tab_content = tab['tabRenderer'].get('content', {})

                        # Check for richGridRenderer (newer layout)
                        if 'richGridRenderer' in tab_content:
                            contents = tab_content['richGridRenderer'].get('contents', [])

                            for item in contents:
                                if 'richItemRenderer' in item:
                                    video_renderer = item['richItemRenderer']['content'].get('videoRenderer', {})
                                    video_info = self._extract_video_info(video_renderer, cutoff_date)
                                    if video_info:
                                        videos.append(video_info)

                        # Check for sectionListRenderer (older layout)
                        elif 'sectionListRenderer' in tab_content:
                            contents = tab_content['sectionListRenderer'].get('contents', [])

                            for section in contents:
                                if 'itemSectionRenderer' in section:
                                    items = section['itemSectionRenderer'].get('contents', [])

                                    for item in items:
                                        if 'gridRenderer' in item:
                                            grid_items = item['gridRenderer'].get('items', [])

                                            for grid_item in grid_items:
                                                if 'gridVideoRenderer' in grid_item:
                                                    video_info = self._extract_video_info(
                                                        grid_item['gridVideoRenderer'],
                                                        cutoff_date
                                                    )
                                                    if video_info:
                                                        videos.append(video_info)
            except (KeyError, TypeError) as e:
                print(f"Error parsing video data: {e}")
                return []

            print(f"Found {len(videos)} recent streams (last {days_back} days)")
            return videos

        except Exception as e:
            print(f"Error fetching streams: {str(e)}")
            return []

    def _extract_video_info(self, video_renderer: dict, cutoff_date: datetime) -> dict:
        """
        Extract video information from video renderer.

        Args:
            video_renderer: Video renderer dictionary from YouTube data
            cutoff_date: Cutoff date for filtering videos

        Returns:
            Dictionary with video info or None if video doesn't meet criteria
        """
        try:
            video_id = video_renderer.get('videoId')
            if not video_id:
                return None

            # Get title
            title_runs = video_renderer.get('title', {}).get('runs', [])
            title = title_runs[0]['text'] if title_runs else 'Unknown Title'

            # Get published date
            published_text = ''
            if 'publishedTimeText' in video_renderer:
                published_text = video_renderer['publishedTimeText'].get('simpleText', '')

            # Parse relative date (e.g., "2 days ago", "1 week ago")
            published_date = self._parse_relative_date(published_text)

            # Check if within date range
            if published_date and published_date >= cutoff_date:
                return {
                    'video_id': video_id,
                    'title': title,
                    'published_date': published_date,
                    'published_text': published_text
                }

            # Also check title for date pattern (e.g., "AVC 185 10132025")
            # This catches videos that might have been streamed within the last 6 days
            date_match = re.search(r'(\d{8})', title)
            if date_match:
                date_str = date_match.group(1)
                try:
                    title_date = datetime.strptime(date_str, '%m%d%Y')
                    if title_date >= cutoff_date:
                        return {
                            'video_id': video_id,
                            'title': title,
                            'published_date': title_date,
                            'published_text': f"Date from title: {title_date.strftime('%Y-%m-%d')}"
                        }
                except ValueError:
                    pass

            return None

        except Exception as e:
            print(f"Error extracting video info: {e}")
            return None

    def _parse_relative_date(self, relative_text: str) -> datetime:
        """
        Parse relative date text like "2 days ago" into datetime.

        Args:
            relative_text: Relative date string

        Returns:
            Datetime object or None
        """
        if not relative_text:
            return None

        try:
            # Parse patterns like "X days ago", "X weeks ago", etc.
            match = re.search(r'(\d+)\s+(second|minute|hour|day|week|month|year)s?\s+ago', relative_text.lower())

            if match:
                amount = int(match.group(1))
                unit = match.group(2)

                now = datetime.now()

                if unit == 'second':
                    return now - timedelta(seconds=amount)
                elif unit == 'minute':
                    return now - timedelta(minutes=amount)
                elif unit == 'hour':
                    return now - timedelta(hours=amount)
                elif unit == 'day':
                    return now - timedelta(days=amount)
                elif unit == 'week':
                    return now - timedelta(weeks=amount)
                elif unit == 'month':
                    return now - timedelta(days=amount * 30)
                elif unit == 'year':
                    return now - timedelta(days=amount * 365)

            # If it says "Streamed X ago", assume it's recent
            if 'streamed' in relative_text.lower():
                return datetime.now()

            return None

        except Exception as e:
            print(f"Error parsing date: {e}")
            return None

    def download_transcripts(self, videos: list, output_format: str = 'text-ts') -> None:
        """
        Download transcripts for a list of videos.

        Args:
            videos: List of video dictionaries
            output_format: Format for transcript output
        """
        print(f"\nDownloading transcripts for {len(videos)} videos...")

        for i, video in enumerate(videos, 1):
            try:
                video_id = video['video_id']
                title = video['title']

                print(f"\n[{i}/{len(videos)}] Processing: {title}")
                print(f"  Video ID: {video_id}")
                print(f"  Published: {video.get('published_text', 'Unknown')}")

                # Download transcript
                transcript = self.downloader.get_transcript(video_id)

                # Format transcript
                if output_format == 'text-ts':
                    content = self.downloader.format_as_text_with_timestamps(transcript)
                    extension = 'txt'
                elif output_format == 'srt':
                    content = self.downloader.format_as_srt(transcript)
                    extension = 'srt'
                elif output_format == 'json':
                    content = json.dumps(transcript, indent=2, ensure_ascii=False)
                    extension = 'json'
                else:
                    content = self.downloader.format_as_text(transcript)
                    extension = 'txt'

                # Get video title for filename
                video_title = self.downloader.get_video_title(video_id)
                filename = f"{video_title}.{extension}"

                # Save transcript
                file_path = self.downloader.save_transcript(content, filename)

                print(f"  [SUCCESS] Saved to: {file_path}")
                print(f"  Segments: {len(transcript)}")

            except Exception as e:
                print(f"  [ERROR] Failed to download transcript: {str(e)}")
                continue


def main():
    """Main entry point."""
    if len(sys.argv) < 2:
        print("Usage: python fetch_weekly_lectures.py <channel_url> [options]")
        print("\nOptions:")
        print("  --days <number>      Days to look back (default: 6)")
        print("  --format <format>    Output format: text, text-ts, srt, json (default: text-ts)")
        print("\nExample:")
        print("  python fetch_weekly_lectures.py https://www.youtube.com/@CaseyFarinaGCC/streams")
        print("  python fetch_weekly_lectures.py https://www.youtube.com/@CaseyFarinaGCC/streams --days 7")
        sys.exit(1)

    channel_url = sys.argv[1]

    # Parse arguments
    days_back = 6
    output_format = 'text-ts'

    args = sys.argv[2:]
    i = 0
    while i < len(args):
        if args[i] == '--days' and i + 1 < len(args):
            days_back = int(args[i + 1])
            i += 2
        elif args[i] == '--format' and i + 1 < len(args):
            output_format = args[i + 1]
            i += 2
        else:
            i += 1

    try:
        # Initialize fetcher
        fetcher = ChannelStreamFetcher(channel_url)

        # Fetch recent streams
        print(f"Fetching livestreams from the last {days_back} days...")
        videos = fetcher.fetch_recent_streams(days_back=days_back)

        if not videos:
            print("\nNo recent streams found.")
            sys.exit(0)

        # Display found videos
        print(f"\n{'='*60}")
        print(f"Found {len(videos)} recent stream(s):")
        print(f"{'='*60}")
        for video in videos:
            print(f"  - {video['title']}")
            print(f"    ID: {video['video_id']}")
            print(f"    Published: {video.get('published_text', 'Unknown')}")
            print()

        # Download transcripts
        fetcher.download_transcripts(videos, output_format=output_format)

        print(f"\n{'='*60}")
        print("Download complete!")
        print(f"{'='*60}")

    except Exception as e:
        print(f"Error: {str(e)}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()

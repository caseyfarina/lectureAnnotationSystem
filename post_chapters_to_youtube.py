#!/usr/bin/env python3
"""
Post YouTube Chapters to Comments
Posts generated chapter timestamps as comments on YouTube videos.
"""

import sys
import os
import pickle
from pathlib import Path
from typing import Optional
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError


class YouTubeChapterPoster:
    """Posts chapter timestamps as comments on YouTube videos."""

    SCOPES = ['https://www.googleapis.com/auth/youtube.force-ssl']

    def __init__(self, credentials_file: Optional[str] = None):
        """
        Initialize the YouTube chapter poster.

        Args:
            credentials_file: Path to OAuth client secrets JSON file
        """
        self.credentials_file = credentials_file or self._find_credentials_file()
        self.youtube = None

    def _find_credentials_file(self) -> Optional[str]:
        """
        Look for credentials file in common locations.

        Returns:
            Path to credentials file or None
        """
        # Check for exact filenames first
        possible_names = [
            'client_secrets.json',
            'client_secret.json',
            'credentials.json',
            'oauth_credentials.json'
        ]

        for name in possible_names:
            if Path(name).exists():
                return name

            script_dir_path = Path(__file__).parent / name
            if script_dir_path.exists():
                return str(script_dir_path)

        # Look for any file matching client_secret pattern
        import glob
        pattern = 'client_secret*.json'
        matches = glob.glob(pattern)
        if matches:
            return matches[0]

        return None

    def authenticate(self) -> None:
        """
        Authenticate with YouTube API using OAuth 2.0.

        This will open a browser window for first-time authentication.
        Credentials are cached in token.pickle for subsequent uses.
        """
        credentials = None
        token_file = 'token.pickle'

        # Check for existing token
        if os.path.exists(token_file):
            print("Loading saved credentials...")
            with open(token_file, 'rb') as token:
                credentials = pickle.load(token)

        # If no valid credentials, do OAuth flow
        if not credentials or not credentials.valid:
            if credentials and credentials.expired and credentials.refresh_token:
                print("Refreshing expired credentials...")
                credentials.refresh(Request())
            else:
                if not self.credentials_file:
                    raise FileNotFoundError(
                        "OAuth credentials file not found. Please download from Google Cloud Console:\n"
                        "1. Go to https://console.cloud.google.com/\n"
                        "2. Enable YouTube Data API v3\n"
                        "3. Create OAuth 2.0 credentials\n"
                        "4. Download JSON and save as 'client_secrets.json'"
                    )

                print("Starting OAuth authentication flow...")
                print("A browser window will open for authorization...")
                flow = InstalledAppFlow.from_client_secrets_file(
                    self.credentials_file, self.SCOPES)
                credentials = flow.run_local_server(port=0)

            # Save credentials for next time
            with open(token_file, 'wb') as token:
                pickle.dump(credentials, token)
            print("Credentials saved for future use.")

        self.youtube = build('youtube', 'v3', credentials=credentials)
        print("Authentication successful!")

    def post_comment(self, video_id: str, comment_text: str) -> str:
        """
        Post a comment on a YouTube video.

        Args:
            video_id: YouTube video ID
            comment_text: Text of the comment to post

        Returns:
            Comment ID of the posted comment
        """
        if not self.youtube:
            raise RuntimeError("Not authenticated. Call authenticate() first.")

        try:
            request = self.youtube.commentThreads().insert(
                part="snippet",
                body={
                    "snippet": {
                        "videoId": video_id,
                        "topLevelComment": {
                            "snippet": {
                                "textOriginal": comment_text
                            }
                        }
                    }
                }
            )
            response = request.execute()
            comment_id = response['id']

            print(f"Comment posted successfully! Comment ID: {comment_id}")
            return comment_id

        except HttpError as e:
            error_content = e.content.decode('utf-8') if e.content else str(e)
            raise Exception(f"Failed to post comment: {error_content}")

    def post_chapters(self, video_id: str, chapters_file: str) -> str:
        """
        Post chapter timestamps from file as a comment.

        Args:
            video_id: YouTube video ID
            chapters_file: Path to file containing chapters

        Returns:
            Comment ID of the posted comment
        """
        # Read chapters from file
        chapters_path = Path(chapters_file)
        if not chapters_path.exists():
            raise FileNotFoundError(f"Chapters file not found: {chapters_file}")

        chapters_text = chapters_path.read_text(encoding='utf-8').strip()

        # Format comment with header
        comment_text = f"📚 VIDEO CHAPTERS:\n\n{chapters_text}\n\n---\n✨ Auto-generated timestamps"

        # Post comment
        return self.post_comment(video_id, comment_text)


def extract_video_id(url_or_id: str) -> str:
    """
    Extract video ID from YouTube URL or return ID if already provided.

    Args:
        url_or_id: YouTube URL or video ID

    Returns:
        Video ID string
    """
    import re

    patterns = [
        r'(?:youtube\.com\/watch\?v=|youtu\.be\/|youtube\.com\/embed\/)([^&\n?#]+)',
        r'^([a-zA-Z0-9_-]{11})$'
    ]

    for pattern in patterns:
        match = re.search(pattern, url_or_id)
        if match:
            return match.group(1)

    raise ValueError(f"Could not extract video ID from: {url_or_id}")


def main():
    """Main CLI entry point."""
    if len(sys.argv) < 3:
        print("Usage: python post_chapters_to_youtube.py <video_url_or_id> <chapters_file>")
        print("\nExample:")
        print("  python post_chapters_to_youtube.py pHSZC90KT8c transcripts/AVC_185_10132025_chapters.txt")
        print("  python post_chapters_to_youtube.py 'https://www.youtube.com/watch?v=pHSZC90KT8c' transcripts/AVC_185_10132025_chapters.txt")
        print("\nNote: First run will open browser for OAuth authentication.")
        sys.exit(1)

    video_url_or_id = sys.argv[1]
    chapters_file = sys.argv[2]

    try:
        # Extract video ID
        video_id = extract_video_id(video_url_or_id)
        print(f"Video ID: {video_id}")

        # Initialize poster
        poster = YouTubeChapterPoster()

        # Authenticate
        poster.authenticate()

        # Post chapters
        print(f"\nPosting chapters from: {chapters_file}")
        comment_id = poster.post_chapters(video_id, chapters_file)

        print(f"\n{'='*60}")
        print("SUCCESS!")
        print(f"{'='*60}")
        print(f"Chapters posted to: https://www.youtube.com/watch?v={video_id}")
        print(f"Comment ID: {comment_id}")
        print("\nTip: You can pin this comment from YouTube Studio to keep it at the top!")

    except FileNotFoundError as e:
        print(f"Error: {str(e)}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error: {str(e)}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
Process Weekly Lectures - Complete Workflow
Fetches transcripts, generates chapters, reviews them, and posts to YouTube.
"""

import sys
import subprocess
import time
from pathlib import Path
from fetch_weekly_lectures import ChannelStreamFetcher
from generate_chapters import ChapterGenerator
from post_chapters_to_youtube import YouTubeChapterPoster, extract_video_id


def fetch_recent_lectures(channel_url: str, days_back: int = 6):
    """
    Fetch recent lecture transcripts.

    Args:
        channel_url: YouTube channel URL
        days_back: Days to look back

    Returns:
        List of video dictionaries
    """
    print("="*60)
    print("STEP 1: FETCHING RECENT LECTURES")
    print("="*60)

    fetcher = ChannelStreamFetcher(channel_url)
    videos = fetcher.fetch_recent_streams(days_back=days_back)

    if not videos:
        print("\nNo recent videos found.")
        return []

    print(f"\nFound {len(videos)} recent lecture(s):")
    for i, video in enumerate(videos, 1):
        print(f"  {i}. {video['title']} (ID: {video['video_id']})")

    # Download transcripts
    fetcher.download_transcripts(videos, output_format='text-ts')

    return videos


def generate_all_chapters(videos: list, max_chapters: int = 15):
    """
    Generate chapters for all videos.

    Args:
        videos: List of video dictionaries
        max_chapters: Max chapters per video

    Returns:
        Dictionary mapping video_id to chapters data
    """
    print("\n" + "="*60)
    print("STEP 2: GENERATING CHAPTERS")
    print("="*60)

    generator = ChapterGenerator()
    chapters_data = {}

    for i, video in enumerate(videos, 1):
        print(f"\n[{i}/{len(videos)}] Generating chapters for: {video['title']}")

        # Try to find the transcript file with various filename variations
        # Original title might be: "AVC 185: 10/15/2025" or "AVC185:10/15/2025" or "AVC 185 :10/15/2025"
        # Saved filename removes invalid chars: "AVC 185 10152025.txt"

        transcript_file = None
        transcripts_dir = Path("transcripts")

        # Try exact match first (with title cleaning)
        clean_title = video['title'].replace(':', '').replace('/', '')
        possible_file = transcripts_dir / f"{clean_title}.txt"

        if possible_file.exists():
            transcript_file = possible_file
        else:
            # Try to find by pattern matching
            # Extract course code and date pattern (e.g., "AVC 185" and "10152025")
            import re

            # Look for pattern like "AVC 185" or "AVC185"
            course_match = re.search(r'AVC\s*(\d+)', video['title'], re.IGNORECASE)
            # Look for date pattern like "10/15/2025" or "10152025"
            date_match = re.search(r'(\d{1,2})[/\s]*(\d{1,2})[/\s]*(\d{4})', video['title'])

            if course_match and date_match:
                course_num = course_match.group(1)
                month = date_match.group(1).zfill(2)
                day = date_match.group(2).zfill(2)
                year = date_match.group(3)

                # Try different filename patterns
                patterns = [
                    f"AVC {course_num} {month}{day}{year}.txt",
                    f"AVC{course_num} {month}{day}{year}.txt",
                    f"AVC {course_num}  {month}{day}{year}.txt",  # double space
                ]

                for pattern in patterns:
                    possible_file = transcripts_dir / pattern
                    if possible_file.exists():
                        transcript_file = possible_file
                        break

        if not transcript_file:
            print(f"  Warning: Transcript not found for {video['title']}")
            print(f"  Searched for patterns in: {transcripts_dir}")
            continue

        # Load transcript
        transcript = generator.load_transcript(str(transcript_file))

        # Generate chapters
        try:
            chapters = generator.generate_chapters(
                transcript=transcript,
                max_chapters=max_chapters,
                compress=True
            )

            # Save chapters
            chapters_file = transcript_file.with_name(f"{transcript_file.stem}_chapters.txt")
            generator.save_chapters(chapters, str(chapters_file), format='youtube')

            chapters_data[video['video_id']] = {
                'title': video['title'],
                'chapters': chapters,
                'chapters_file': str(chapters_file),
                'formatted': generator.format_chapters_for_youtube(chapters)
            }

            # Rate limiting: Wait 15 seconds between API calls to avoid hitting 30k tokens/minute limit
            if i < len(videos):
                print(f"  Waiting 15 seconds to avoid rate limits...")
                time.sleep(15)

        except Exception as e:
            print(f"  Error generating chapters: {str(e)}")
            print(f"  Skipping this video. You can retry later.")
            continue

    return chapters_data


def review_chapters(chapters_data: dict):
    """
    Display all chapters for review.

    Args:
        chapters_data: Dictionary of chapters data

    Returns:
        Boolean indicating if user wants to proceed
    """
    print("\n" + "="*60)
    print("STEP 3: REVIEW CHAPTERS")
    print("="*60)

    for video_id, data in chapters_data.items():
        print(f"\n{'='*60}")
        print(f"VIDEO: {data['title']}")
        print(f"VIDEO ID: {video_id}")
        print(f"CHAPTERS ({len(data['chapters'])}):")
        print(f"{'='*60}")
        print(data['formatted'])
        print()

    print("\n" + "="*60)
    print(f"Total videos: {len(chapters_data)}")
    print("="*60)

    # Ask for confirmation
    while True:
        response = input("\nPost these chapters to YouTube? (yes/no/edit): ").lower().strip()

        if response in ['yes', 'y']:
            return True
        elif response in ['no', 'n']:
            print("Aborted. Chapters saved to files but not posted.")
            return False
        elif response in ['edit', 'e']:
            print("\nChapters are saved in the transcripts folder.")
            print("Edit the *_chapters.txt files and run this script again with --skip-generate")
            return False
        else:
            print("Please enter 'yes', 'no', or 'edit'")


def post_all_chapters(chapters_data: dict):
    """
    Post chapters to YouTube for all videos.

    Args:
        chapters_data: Dictionary of chapters data
    """
    print("\n" + "="*60)
    print("STEP 4: POSTING TO YOUTUBE")
    print("="*60)

    poster = YouTubeChapterPoster()

    # Authenticate once
    print("\nAuthenticating with YouTube...")
    poster.authenticate()

    results = []

    for i, (video_id, data) in enumerate(chapters_data.items(), 1):
        print(f"\n[{i}/{len(chapters_data)}] Posting to: {data['title']}")

        try:
            comment_id = poster.post_chapters(video_id, data['chapters_file'])
            results.append({
                'video_id': video_id,
                'title': data['title'],
                'success': True,
                'comment_id': comment_id
            })
            print(f"  ✓ Success! Comment ID: {comment_id}")

        except Exception as e:
            results.append({
                'video_id': video_id,
                'title': data['title'],
                'success': False,
                'error': str(e)
            })
            print(f"  ✗ Failed: {str(e)}")

    # Summary
    print("\n" + "="*60)
    print("SUMMARY")
    print("="*60)

    successful = [r for r in results if r['success']]
    failed = [r for r in results if not r['success']]

    print(f"\nSuccessful: {len(successful)}/{len(results)}")
    for result in successful:
        print(f"  ✓ {result['title']}")
        print(f"    https://www.youtube.com/watch?v={result['video_id']}")

    if failed:
        print(f"\nFailed: {len(failed)}/{len(results)}")
        for result in failed:
            print(f"  ✗ {result['title']}")
            print(f"    Error: {result['error']}")


def main():
    """Main entry point."""
    if len(sys.argv) < 2:
        print("Usage: python process_weekly_lectures.py <channel_url> [options]")
        print("\nOptions:")
        print("  --days <n>              Days to look back (default: 6)")
        print("  --max-chapters <n>      Max chapters per video (default: 15)")
        print("  --skip-fetch            Skip fetching transcripts (use existing)")
        print("  --skip-generate         Skip generating chapters (use existing)")
        print("  --no-post               Generate but don't post to YouTube")
        print("\nExample:")
        print("  python process_weekly_lectures.py https://www.youtube.com/@CaseyFarinaGCC/streams")
        print("  python process_weekly_lectures.py https://www.youtube.com/@CaseyFarinaGCC/streams --days 7")
        sys.exit(1)

    channel_url = sys.argv[1]

    # Parse options
    days_back = 6
    max_chapters = 15
    skip_fetch = False
    skip_generate = False
    no_post = False

    args = sys.argv[2:]
    i = 0
    while i < len(args):
        if args[i] == '--days' and i + 1 < len(args):
            days_back = int(args[i + 1])
            i += 2
        elif args[i] == '--max-chapters' and i + 1 < len(args):
            max_chapters = int(args[i + 1])
            i += 2
        elif args[i] == '--skip-fetch':
            skip_fetch = True
            i += 1
        elif args[i] == '--skip-generate':
            skip_generate = True
            i += 1
        elif args[i] == '--no-post':
            no_post = True
            i += 1
        else:
            i += 1

    try:
        # Step 1: Fetch transcripts
        if not skip_fetch:
            videos = fetch_recent_lectures(channel_url, days_back)
            if not videos:
                sys.exit(0)
        else:
            # Load video info from existing transcripts
            print("Using existing transcripts...")
            videos = []
            transcript_dir = Path("transcripts")
            for transcript_file in transcript_dir.glob("*.txt"):
                if not transcript_file.name.endswith("_chapters.txt"):
                    # Extract video ID from filename (assuming format like "AVC 185 10152025.txt")
                    videos.append({
                        'title': transcript_file.stem,
                        'video_id': 'unknown'  # Will need manual ID for posting
                    })

        # Step 2: Generate chapters
        if not skip_generate:
            chapters_data = generate_all_chapters(videos, max_chapters)
        else:
            # Load existing chapters
            print("\nUsing existing chapter files...")
            chapters_data = {}
            for video in videos:
                chapters_file = Path("transcripts") / f"{video['title']}_chapters.txt"
                if chapters_file.exists():
                    chapters_text = chapters_file.read_text(encoding='utf-8')
                    # Parse chapters from file
                    chapters = []
                    for line in chapters_text.strip().split('\n'):
                        if line.strip():
                            parts = line.split(' ', 1)
                            if len(parts) == 2:
                                chapters.append({'timestamp': parts[0], 'title': parts[1]})

                    chapters_data[video['video_id']] = {
                        'title': video['title'],
                        'chapters': chapters,
                        'chapters_file': str(chapters_file),
                        'formatted': chapters_text
                    }

        if not chapters_data:
            print("No chapters to process.")
            sys.exit(0)

        # Step 3: Review
        proceed = review_chapters(chapters_data)

        if not proceed:
            sys.exit(0)

        # Step 4: Post to YouTube
        if not no_post:
            post_all_chapters(chapters_data)
        else:
            print("\n--no-post flag set. Skipping YouTube posting.")

        print("\n" + "="*60)
        print("COMPLETE!")
        print("="*60)

    except KeyboardInterrupt:
        print("\n\nInterrupted by user.")
        sys.exit(1)
    except Exception as e:
        print(f"\nError: {str(e)}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()

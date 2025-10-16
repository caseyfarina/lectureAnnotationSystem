#!/usr/bin/env python3
"""
Example usage of the TranscriptDownloader class
"""

from transcript_downloader import TranscriptDownloader

# Initialize the downloader
downloader = TranscriptDownloader()

# Example 1: Download transcript from a video ID
video_id = "dQw4w9WgXcQ"
print(f"Example 1: Downloading transcript for video {video_id}")

try:
    transcript = downloader.get_transcript(video_id)
    text = downloader.format_as_text(transcript)
    print(f"Transcript preview: {text[:200]}...")
except Exception as e:
    print(f"Error: {e}")

print("\n" + "="*50 + "\n")

# Example 2: List available transcript languages
print(f"Example 2: Listing available transcripts")
try:
    available = downloader.list_available_transcripts(video_id)
    print("Manual transcripts:", available['manual'])
    print("Generated transcripts:", available['generated'])
except Exception as e:
    print(f"Error: {e}")

print("\n" + "="*50 + "\n")

# Example 3: Download and save as SRT
print("Example 3: Saving transcript as SRT format")
try:
    transcript = downloader.get_transcript(video_id)
    srt_content = downloader.format_as_srt(transcript)
    file_path = downloader.save_transcript(srt_content, f"{video_id}_example.srt")
    print(f"Saved to: {file_path}")
except Exception as e:
    print(f"Error: {e}")

print("\n" + "="*50 + "\n")

# Example 4: Extract video ID from different URL formats
print("Example 4: Extracting video IDs from URLs")
urls = [
    "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
    "https://youtu.be/dQw4w9WgXcQ",
    "https://www.youtube.com/embed/dQw4w9WgXcQ",
    "dQw4w9WgXcQ"
]

for url in urls:
    try:
        extracted_id = downloader.extract_video_id(url)
        print(f"{url} -> {extracted_id}")
    except Exception as e:
        print(f"Error with {url}: {e}")

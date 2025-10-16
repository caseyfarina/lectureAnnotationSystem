#!/usr/bin/env python3
"""
Generate YouTube Chapter Timestamps
Uses Claude AI to intelligently analyze transcripts and generate chapter timestamps.
"""

import sys
import os
import json
import re
from pathlib import Path
from typing import List, Dict, Optional
from anthropic import Anthropic
from transcript_compressor import TranscriptCompressor


class ChapterGenerator:
    """Generates YouTube chapter timestamps using Claude AI."""

    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize the chapter generator.

        Args:
            api_key: Anthropic API key (or set ANTHROPIC_API_KEY environment variable or API_KEYS.txt file)
        """
        self.api_key = api_key or self._load_api_key_from_file() or os.environ.get('ANTHROPIC_API_KEY')
        if not self.api_key:
            raise ValueError(
                "Anthropic API key required. Set ANTHROPIC_API_KEY environment variable, "
                "create API_KEYS.txt file, or pass api_key parameter."
            )

        self.client = Anthropic(api_key=self.api_key)

    def _load_api_key_from_file(self) -> Optional[str]:
        """
        Load API key from API_KEYS.txt file.

        Returns:
            API key string or None if file doesn't exist
        """
        try:
            # Check in current directory and script directory
            possible_paths = [
                Path('API_KEYS.txt'),
                Path(__file__).parent / 'API_KEYS.txt'
            ]

            for path in possible_paths:
                if path.exists():
                    content = path.read_text(encoding='utf-8')
                    # Look for line with "Claude API Key = ..."
                    for line in content.split('\n'):
                        if 'Claude API Key' in line and '=' in line:
                            key = line.split('=', 1)[1].strip()
                            if key:
                                return key
            return None
        except Exception as e:
            print(f"Warning: Could not read API_KEYS.txt: {e}")
            return None

    def load_transcript(self, file_path: str) -> str:
        """
        Load transcript from file.

        Args:
            file_path: Path to transcript file

        Returns:
            Transcript content as string
        """
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"Transcript file not found: {file_path}")

        return path.read_text(encoding='utf-8')

    def generate_chapters(
        self,
        transcript: str,
        model: str = "claude-sonnet-4-20250514",
        max_chapters: int = 15,
        compress: bool = True
    ) -> List[Dict[str, str]]:
        """
        Generate chapter timestamps from transcript using Claude AI.

        Args:
            transcript: Full transcript text with timestamps
            model: Claude model to use
            max_chapters: Maximum number of chapters to generate
            compress: Apply compression to reduce token usage

        Returns:
            List of chapter dictionaries with 'timestamp' and 'title' keys
        """
        # Compress transcript if enabled
        if compress:
            print("Compressing transcript...")
            compressor = TranscriptCompressor()
            transcript, stats = compressor.smart_compress(transcript)
            print(f"  Original: {stats['original_length']:,} chars")
            print(f"  Compressed: {stats['final_length']:,} chars ({stats['compression_ratio']:.1f}% reduction)")

        print(f"Analyzing transcript with Claude AI ({model})...")

        prompt = self._create_chapter_prompt(transcript, max_chapters)

        try:
            response = self.client.messages.create(
                model=model,
                max_tokens=2000,
                temperature=0.3,
                messages=[
                    {
                        "role": "user",
                        "content": prompt
                    }
                ]
            )

            # Extract the response text
            response_text = response.content[0].text

            # Parse the chapters from the response
            chapters = self._parse_chapters_from_response(response_text)

            print(f"Generated {len(chapters)} chapters")
            return chapters

        except Exception as e:
            print(f"Error calling Claude API: {str(e)}")
            raise

    def _create_chapter_prompt(self, transcript: str, max_chapters: int) -> str:
        """
        Create the prompt for Claude to generate chapters.

        Args:
            transcript: Transcript text
            max_chapters: Maximum number of chapters

        Returns:
            Formatted prompt string
        """
        # Use full transcript (Claude can handle up to 200k tokens ~ 600k+ characters)
        return f"""You are an expert at analyzing lecture transcripts and creating meaningful YouTube chapter timestamps.

I have a transcript from an educational lecture. Please analyze it and generate YouTube chapter timestamps that will help students navigate the content.

Guidelines:
1. Generate between 5 and {max_chapters} chapters
2. Chapters should mark significant topic changes or new concepts throughout the ENTIRE lecture
3. Each chapter title should be clear, concise, and descriptive (3-6 words)
4. Use the timestamps from the transcript (format: [MM:SS] or [HH:MM:SS])
5. The first chapter should always start at 0:00 with an introduction/overview title
6. Avoid generic titles like "Part 1" or "Section 2" - be specific about the content
7. Chapter titles should help students find specific topics quickly
8. Make sure to analyze the COMPLETE transcript from beginning to end
9. Include chapters that span the entire length of the video

IMPORTANT PRIVACY RULES:
- NEVER include student names (first or last) in any chapter titles
- If students are presenting work or asking questions, use "Student Feedback" as the label
- When multiple students present different topics, you can note the topic but NOT the student name (e.g., "Student Feedback: Venom Material", "Student Feedback: Spaceship Design")
- Keep all chapters focused on technical content, not individual students
- Protect student privacy at all times - no names whatsoever

Output format (one chapter per line):
0:00 Introduction
MM:SS Student Feedback (if applicable)
MM:SS Chapter Title Here
MM:SS Another Chapter Title

Here is the COMPLETE transcript:

{transcript}

Please generate the chapter timestamps for the ENTIRE lecture now:"""

    def _parse_chapters_from_response(self, response_text: str) -> List[Dict[str, str]]:
        """
        Parse chapter data from Claude's response.

        Args:
            response_text: Raw response text from Claude

        Returns:
            List of chapter dictionaries
        """
        chapters = []

        # Look for lines with timestamp pattern (0:00, 1:23, 12:34, 1:23:45, etc.)
        lines = response_text.strip().split('\n')

        for line in lines:
            line = line.strip()
            if not line:
                continue

            # Match patterns like "0:00 Title" or "1:23:45 Title"
            match = re.match(r'^(\d{1,2}:\d{2}(?::\d{2})?)\s+(.+)$', line)
            if match:
                timestamp = match.group(1)
                title = match.group(2).strip()

                # Clean up title (remove extra whitespace, quotes, etc.)
                title = re.sub(r'\s+', ' ', title)
                title = title.strip('"\'')

                chapters.append({
                    'timestamp': timestamp,
                    'title': title
                })

        # Ensure first chapter starts at 0:00
        if chapters and chapters[0]['timestamp'] != '0:00':
            chapters.insert(0, {
                'timestamp': '0:00',
                'title': 'Introduction'
            })

        return chapters

    def format_chapters_for_youtube(self, chapters: List[Dict[str, str]]) -> str:
        """
        Format chapters in YouTube description format.

        Args:
            chapters: List of chapter dictionaries

        Returns:
            Formatted string ready for YouTube description
        """
        lines = []
        for chapter in chapters:
            lines.append(f"{chapter['timestamp']} {chapter['title']}")

        return '\n'.join(lines)

    def save_chapters(
        self,
        chapters: List[Dict[str, str]],
        output_file: str,
        format: str = 'youtube'
    ) -> None:
        """
        Save chapters to file.

        Args:
            chapters: List of chapter dictionaries
            output_file: Output file path
            format: Output format ('youtube', 'json', or 'markdown')
        """
        output_path = Path(output_file)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        if format == 'json':
            content = json.dumps(chapters, indent=2, ensure_ascii=False)
        elif format == 'markdown':
            lines = ['# Chapters\n']
            for chapter in chapters:
                lines.append(f"- **{chapter['timestamp']}** - {chapter['title']}")
            content = '\n'.join(lines)
        else:  # youtube format (default)
            content = self.format_chapters_for_youtube(chapters)

        output_path.write_text(content, encoding='utf-8')
        print(f"Chapters saved to: {output_file}")


def main():
    """Main CLI entry point."""
    if len(sys.argv) < 2:
        print("Usage: python generate_chapters.py <transcript_file> [options]")
        print("\nOptions:")
        print("  --output <file>      Output file path (default: auto-generated)")
        print("  --format <format>    Output format: youtube, json, markdown (default: youtube)")
        print("  --max-chapters <n>   Maximum number of chapters (default: 15)")
        print("  --model <model>      Claude model to use (default: claude-sonnet-4-20250514)")
        print("\nEnvironment Variables:")
        print("  ANTHROPIC_API_KEY    Your Anthropic API key (required)")
        print("\nExamples:")
        print("  python generate_chapters.py transcripts/AVC_185_10132025.txt")
        print("  python generate_chapters.py transcripts/AVC_185_10132025.txt --output chapters.txt")
        print("  python generate_chapters.py transcripts/AVC_185_10132025.txt --format json")
        sys.exit(1)

    transcript_file = sys.argv[1]

    # Parse arguments
    output_file = None
    output_format = 'youtube'
    max_chapters = 15
    model = "claude-sonnet-4-20250514"

    args = sys.argv[2:]
    i = 0
    while i < len(args):
        if args[i] == '--output' and i + 1 < len(args):
            output_file = args[i + 1]
            i += 2
        elif args[i] == '--format' and i + 1 < len(args):
            output_format = args[i + 1]
            i += 2
        elif args[i] == '--max-chapters' and i + 1 < len(args):
            max_chapters = int(args[i + 1])
            i += 2
        elif args[i] == '--model' and i + 1 < len(args):
            model = args[i + 1]
            i += 2
        else:
            i += 1

    # Generate default output filename if not specified
    if output_file is None:
        input_path = Path(transcript_file)
        if output_format == 'json':
            output_file = input_path.with_name(f"{input_path.stem}_chapters.json")
        elif output_format == 'markdown':
            output_file = input_path.with_name(f"{input_path.stem}_chapters.md")
        else:
            output_file = input_path.with_name(f"{input_path.stem}_chapters.txt")

    try:
        # Initialize generator
        generator = ChapterGenerator()

        # Load transcript
        print(f"Loading transcript: {transcript_file}")
        transcript = generator.load_transcript(transcript_file)

        transcript_length = len(transcript)
        print(f"Transcript length: {transcript_length:,} characters")

        # Generate chapters
        chapters = generator.generate_chapters(
            transcript=transcript,
            model=model,
            max_chapters=max_chapters
        )

        if not chapters:
            print("No chapters were generated. Please check the transcript format.")
            sys.exit(1)

        # Display chapters
        print(f"\n{'='*60}")
        print("Generated Chapters:")
        print(f"{'='*60}")
        print(generator.format_chapters_for_youtube(chapters))
        print(f"{'='*60}\n")

        # Save chapters
        generator.save_chapters(chapters, str(output_file), format=output_format)

        print(f"\nSuccess! Chapters have been generated and saved.")
        print(f"You can copy the content from {output_file} directly to your YouTube video description.")

    except FileNotFoundError as e:
        print(f"Error: {str(e)}", file=sys.stderr)
        sys.exit(1)
    except ValueError as e:
        print(f"Error: {str(e)}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error: {str(e)}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()

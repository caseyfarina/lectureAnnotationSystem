#!/usr/bin/env python3
"""
Transcript Compression Utilities
Intelligent compression techniques to reduce transcript size for AI analysis.
"""

import re
from typing import List, Tuple


class TranscriptCompressor:
    """Compresses transcripts while preserving meaningful content and timestamps."""

    # Common filler words and phrases to remove
    FILLER_WORDS = [
        'um', 'uh', 'ah', 'er', 'hmm', 'mm', 'mhm', 'mmm',
        'like', 'you know', 'i mean', 'sort of', 'kind of',
        'basically', 'actually', 'literally', 'right',
        'okay', 'alright', 'all right', 'so yeah', 'yeah so',
    ]

    # Repeated phrases that add no value
    REPEATED_PATTERNS = [
        r'\[Music\]',
        r'\[Applause\]',
        r'\[Laughter\]',
        r'\[Inaudible\]',
        r'\[Background noise\]',
    ]

    @staticmethod
    def compress_transcript(
        transcript: str,
        remove_fillers: bool = True,
        remove_repeated_words: bool = True,
        remove_extra_whitespace: bool = True,
        remove_music_tags: bool = True,
        condense_repetition: bool = True,
        preserve_timestamps: bool = True
    ) -> Tuple[str, dict]:
        """
        Compress transcript using multiple techniques.

        Args:
            transcript: Original transcript text
            remove_fillers: Remove filler words (um, uh, etc.)
            remove_repeated_words: Remove immediately repeated words
            remove_extra_whitespace: Collapse multiple spaces
            remove_music_tags: Remove [Music], [Applause], etc.
            condense_repetition: Condense repeated similar sentences
            preserve_timestamps: Keep timestamp markers

        Returns:
            Tuple of (compressed_transcript, compression_stats)
        """
        original_length = len(transcript)
        compressed = transcript

        stats = {
            'original_length': original_length,
            'original_lines': len(transcript.split('\n')),
        }

        # Remove music and sound effect tags
        if remove_music_tags:
            for pattern in TranscriptCompressor.REPEATED_PATTERNS:
                compressed = re.sub(pattern, '', compressed, flags=re.IGNORECASE)
            stats['music_tags_removed'] = True

        # Remove filler words
        if remove_fillers:
            compressed = TranscriptCompressor._remove_filler_words(compressed, preserve_timestamps)
            stats['fillers_removed'] = True

        # Remove repeated words (stuttering)
        if remove_repeated_words:
            compressed = TranscriptCompressor._remove_repeated_words(compressed, preserve_timestamps)
            stats['repeated_words_removed'] = True

        # Condense repetitive content
        if condense_repetition:
            compressed = TranscriptCompressor._condense_repetition(compressed, preserve_timestamps)
            stats['repetition_condensed'] = True

        # Clean up extra whitespace
        if remove_extra_whitespace:
            # Remove multiple spaces
            compressed = re.sub(r' +', ' ', compressed)
            # Remove multiple blank lines
            compressed = re.sub(r'\n\n+', '\n\n', compressed)
            # Remove trailing spaces
            compressed = '\n'.join(line.rstrip() for line in compressed.split('\n'))
            stats['whitespace_cleaned'] = True

        final_length = len(compressed)
        stats['final_length'] = final_length
        stats['final_lines'] = len(compressed.split('\n'))
        stats['compression_ratio'] = (1 - final_length / original_length) * 100
        stats['space_saved'] = original_length - final_length

        return compressed, stats

    @staticmethod
    def _remove_filler_words(text: str, preserve_timestamps: bool = True) -> str:
        """
        Remove filler words while preserving timestamps.

        Args:
            text: Text to process
            preserve_timestamps: Keep timestamp markers

        Returns:
            Text with fillers removed
        """
        lines = text.split('\n')
        cleaned_lines = []

        for line in lines:
            if preserve_timestamps:
                # Split timestamp from content
                match = re.match(r'^(\[\d{1,2}:\d{2}(?::\d{2})?\])\s*(.*)$', line)
                if match:
                    timestamp = match.group(1)
                    content = match.group(2)

                    # Remove filler words from content only
                    for filler in TranscriptCompressor.FILLER_WORDS:
                        # Word boundary matching to avoid partial matches
                        pattern = r'\b' + re.escape(filler) + r'\b'
                        content = re.sub(pattern, '', content, flags=re.IGNORECASE)

                    # Clean up extra spaces
                    content = re.sub(r' +', ' ', content).strip()

                    if content:  # Only keep lines with content
                        cleaned_lines.append(f"{timestamp} {content}")
                else:
                    cleaned_lines.append(line)
            else:
                # Process without preserving timestamps
                for filler in TranscriptCompressor.FILLER_WORDS:
                    pattern = r'\b' + re.escape(filler) + r'\b'
                    line = re.sub(pattern, '', line, flags=re.IGNORECASE)
                cleaned_lines.append(line)

        return '\n'.join(cleaned_lines)

    @staticmethod
    def _remove_repeated_words(text: str, preserve_timestamps: bool = True) -> str:
        """
        Remove immediately repeated words (stuttering).

        Args:
            text: Text to process
            preserve_timestamps: Keep timestamp markers

        Returns:
            Text with repeated words removed
        """
        lines = text.split('\n')
        cleaned_lines = []

        for line in lines:
            if preserve_timestamps:
                match = re.match(r'^(\[\d{1,2}:\d{2}(?::\d{2})?\])\s*(.*)$', line)
                if match:
                    timestamp = match.group(1)
                    content = match.group(2)

                    # Remove repeated words: "the the" -> "the"
                    content = re.sub(r'\b(\w+)\s+\1\b', r'\1', content, flags=re.IGNORECASE)

                    if content.strip():
                        cleaned_lines.append(f"{timestamp} {content}")
                else:
                    cleaned_lines.append(line)
            else:
                line = re.sub(r'\b(\w+)\s+\1\b', r'\1', line, flags=re.IGNORECASE)
                cleaned_lines.append(line)

        return '\n'.join(cleaned_lines)

    @staticmethod
    def _condense_repetition(text: str, preserve_timestamps: bool = True) -> str:
        """
        Condense repeated similar content (e.g., multiple "There we go" lines).

        Args:
            text: Text to process
            preserve_timestamps: Keep timestamp markers

        Returns:
            Text with repetition condensed
        """
        lines = text.split('\n')

        # Track very short lines that are likely repetitive
        short_phrases = {}
        condensed_lines = []
        last_short_phrase = None
        last_short_timestamp = None

        for line in lines:
            if preserve_timestamps:
                match = re.match(r'^(\[\d{1,2}:\d{2}(?::\d{2})?\])\s*(.*)$', line)
                if match:
                    timestamp = match.group(1)
                    content = match.group(2).strip()

                    # If content is very short (likely filler)
                    if len(content) <= 15 and content.lower() in [
                        'there we go', 'here we go', 'okay', 'right',
                        'so', 'yeah', 'cool', 'nice', 'good', 'great',
                        'alright', 'all right', 'let\'s see', 'hang on',
                        'one second', 'hold on', 'um', 'uh', ''
                    ]:
                        # Skip if it's the same as the last short phrase
                        if content.lower() == last_short_phrase:
                            continue
                        last_short_phrase = content.lower()
                        last_short_timestamp = timestamp

                    # Skip empty content lines
                    if not content:
                        continue

                    condensed_lines.append(line)
                else:
                    condensed_lines.append(line)
            else:
                condensed_lines.append(line)

        return '\n'.join(condensed_lines)

    @staticmethod
    def smart_compress(
        transcript: str,
        target_reduction: float = 0.30
    ) -> Tuple[str, dict]:
        """
        Intelligently compress transcript to target reduction percentage.

        Args:
            transcript: Original transcript
            target_reduction: Target compression ratio (0.30 = 30% reduction)

        Returns:
            Tuple of (compressed_transcript, stats)
        """
        # Apply aggressive compression
        compressed, stats = TranscriptCompressor.compress_transcript(
            transcript,
            remove_fillers=True,
            remove_repeated_words=True,
            remove_extra_whitespace=True,
            remove_music_tags=True,
            condense_repetition=True,
            preserve_timestamps=True
        )

        return compressed, stats

    @staticmethod
    def preview_compression(original: str, compressed: str, num_lines: int = 10) -> None:
        """
        Print a preview comparison of original vs compressed.

        Args:
            original: Original transcript
            compressed: Compressed transcript
            num_lines: Number of lines to show in preview
        """
        orig_lines = original.split('\n')[:num_lines]
        comp_lines = compressed.split('\n')[:num_lines]

        print("="*60)
        print("COMPRESSION PREVIEW (First {} lines)".format(num_lines))
        print("="*60)
        print("\nORIGINAL:")
        print("-"*60)
        for line in orig_lines:
            print(line)

        print("\n\nCOMPRESSED:")
        print("-"*60)
        for line in comp_lines:
            print(line)

        print("\n" + "="*60)


def main():
    """CLI for testing compression."""
    import sys
    from pathlib import Path

    if len(sys.argv) < 2:
        print("Usage: python transcript_compressor.py <transcript_file>")
        sys.exit(1)

    file_path = sys.argv[1]
    transcript = Path(file_path).read_text(encoding='utf-8')

    print(f"Original length: {len(transcript):,} characters")
    print(f"Original lines: {len(transcript.split(chr(10))):,}")

    compressed, stats = TranscriptCompressor.smart_compress(transcript)

    print(f"\nCompressed length: {stats['final_length']:,} characters")
    print(f"Compressed lines: {stats['final_lines']:,}")
    print(f"Compression ratio: {stats['compression_ratio']:.1f}%")
    print(f"Space saved: {stats['space_saved']:,} characters")

    TranscriptCompressor.preview_compression(transcript, compressed, num_lines=20)


if __name__ == "__main__":
    main()

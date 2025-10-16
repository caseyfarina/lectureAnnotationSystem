#!/usr/bin/env python3
"""Calculate API costs for chapter generation."""

# Claude Sonnet 4 pricing (as of 2025)
INPUT_COST_PER_MILLION = 3.00  # $3 per million input tokens
OUTPUT_COST_PER_MILLION = 15.00  # $15 per million output tokens

# Compression stats from actual test
COMPRESSED_CHARS = 80729
CHARS_PER_TOKEN = 3.5  # Approximate

# Calculate tokens
input_tokens = COMPRESSED_CHARS / CHARS_PER_TOKEN
output_tokens = 500  # Approximate for chapter generation

# Calculate costs
input_cost = (input_tokens / 1_000_000) * INPUT_COST_PER_MILLION
output_cost = (output_tokens / 1_000_000) * OUTPUT_COST_PER_MILLION
total_per_lecture = input_cost + output_cost

print("="*60)
print("CLAUDE API COST ANALYSIS")
print("="*60)
print(f"\nCompressed transcript: {COMPRESSED_CHARS:,} characters")
print(f"Estimated input tokens: ~{input_tokens:,.0f}")
print(f"Estimated output tokens: ~{output_tokens}")
print(f"\nCost breakdown (Claude Sonnet 4):")
print(f"  Input tokens:  ${input_cost:.4f} ({input_tokens:,.0f} tokens @ ${INPUT_COST_PER_MILLION}/M)")
print(f"  Output tokens: ${output_cost:.4f} ({output_tokens} tokens @ ${OUTPUT_COST_PER_MILLION}/M)")
print(f"\n  TOTAL: ${total_per_lecture:.4f} per lecture")
print(f"\nScaling:")
print(f"  Per week (6 lectures):    ${total_per_lecture * 6:.2f}")
print(f"  Per month (~24 lectures): ${total_per_lecture * 24:.2f}")
print(f"  Per semester (~120):      ${total_per_lecture * 120:.2f}")
print("="*60)

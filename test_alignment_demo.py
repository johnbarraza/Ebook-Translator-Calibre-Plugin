#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Demonstration of alignment improvements - Standalone version
"""
import re


def is_alignment(original, translation, separator):
    """Check if original and translation have same number of parts"""
    if translation is None or translation.strip() == '':
        return True
    pattern = re.compile(separator)
    count_original = len(pattern.split(original.strip()))
    count_translation = len(pattern.split(translation.strip()))
    return count_original == count_translation


def smart_split_translation(translation, separator, target_count, current_count):
    """Intelligently split translation to match target count."""
    sentence_endings = [
        r'([.!?\u3002\uff01\uff1f]+["\'"\'"\u00bb]?\s+)',
        r'([.!?\u3002\uff01\uff1f]+)',
        r'(\n)',
    ]

    parts_needed = target_count - current_count
    if parts_needed <= 0:
        return translation

    for pattern in sentence_endings:
        potential_parts = re.split(pattern, translation)
        sentences = []
        current = ''
        for i, part in enumerate(potential_parts):
            current += part
            if re.match(pattern, part) or i == len(potential_parts) - 1:
                if current.strip():
                    sentences.append(current.strip())
                current = ''

        if len(sentences) >= target_count:
            parts_per_section = len(sentences) / target_count
            result_parts = []
            current_section = []
            for i, sentence in enumerate(sentences):
                current_section.append(sentence)
                if len(current_section) >= parts_per_section or i == len(sentences) - 1:
                    result_parts.append(' '.join(current_section))
                    current_section = []
                    if len(result_parts) == target_count - 1:
                        if i < len(sentences) - 1:
                            result_parts.append(' '.join(sentences[i + 1:]))
                        break

            if len(result_parts) == target_count:
                return separator.join(result_parts)

    return translation


def smart_merge_translation(translation_parts, separator, target_count):
    """Intelligently merge translation parts to match target count."""
    if len(translation_parts) <= target_count:
        return separator.join(translation_parts)

    merged_parts = []
    i = 0
    while i < len(translation_parts) and len(merged_parts) < target_count:
        if len(merged_parts) == target_count - 1:
            merged_parts.append(' '.join(translation_parts[i:]))
            break
        else:
            remaining_parts = len(translation_parts) - i
            remaining_slots = target_count - len(merged_parts)
            parts_per_slot = remaining_parts / remaining_slots
            merge_count = max(1, int(parts_per_slot))
            merged_parts.append(' '.join(translation_parts[i:i + merge_count]))
            i += merge_count

    return separator.join(merged_parts)


def do_alignment_improved(original, translation, separator='\n\n'):
    """Improved alignment algorithm"""
    if translation is None or is_alignment(original, translation, separator):
        return translation

    pattern = re.compile(separator)
    original_parts = pattern.split(original.strip())
    translation_parts = pattern.split(translation.strip())
    count_original = len(original_parts)
    count_translation = len(translation_parts)

    # Strategy 1: Try adding empty lines between paragraphs
    if count_translation < count_original:
        single_separator = separator[0]
        lines = translation.split(single_separator)
        processed_lines = []
        for i, line in enumerate(lines):
            processed_lines.append(line)
            if (line.strip() and i + 1 < len(lines) and lines[i + 1].strip()):
                processed_lines.append('')
        translation = single_separator.join(processed_lines)

        if is_alignment(original, translation, separator):
            return translation

    # Strategy 2: Try intelligent split based on sentence patterns
    if count_translation < count_original:
        translation = smart_split_translation(
            translation, separator, count_original, count_translation)

        if is_alignment(original, translation, separator):
            return translation

    # Strategy 3: Try merging translation parts
    if count_translation > count_original:
        translation = smart_merge_translation(
            translation_parts, separator, count_original)

    return translation


def test_case(name, original, translation, separator='\n\n'):
    """Test a specific alignment case"""
    print(f"\n{'='*70}")
    print(f"Test: {name}")
    print(f"{'='*70}")

    orig_parts = len(original.split(separator))
    trans_parts_before = len(translation.split(separator))

    print(f"Original ({orig_parts} parts):")
    for i, part in enumerate(original.split(separator), 1):
        print(f"  [{i}] {part[:60]}...")

    print(f"\nTranslation BEFORE ({trans_parts_before} parts):")
    for i, part in enumerate(translation.split(separator), 1):
        print(f"  [{i}] {part[:60]}...")

    aligned_before = is_alignment(original, translation, separator)
    print(f"\n[X] Aligned before: {aligned_before}")

    # Apply improved alignment
    result = do_alignment_improved(original, translation, separator)

    trans_parts_after = len(result.split(separator))
    print(f"\nTranslation AFTER ({trans_parts_after} parts):")
    for i, part in enumerate(result.split(separator), 1):
        print(f"  [{i}] {part[:60]}...")

    aligned_after = is_alignment(original, result, separator)

    if aligned_after:
        print(f"\n[OK] SUCCESS: Alignment fixed! ({trans_parts_before} -> {trans_parts_after} parts)")
    else:
        print(f"\n[!!] WARNING: Still not aligned ({trans_parts_before} -> {trans_parts_after} parts)")


def main():
    print("="*70)
    print("ALIGNMENT IMPROVEMENT DEMONSTRATION")
    print("="*70)

    # Test 1: Missing empty lines
    test_case(
        "Case 1: Missing empty lines between paragraphs",
        "First paragraph\n\nSecond paragraph\n\nThird paragraph",
        "Primera oración\nSegunda oración\nTercera oración"
    )

    # Test 2: Too many parts (need merge)
    test_case(
        "Case 2: Too many parts - need to merge",
        "First paragraph\n\nSecond paragraph\n\nThird paragraph",
        "First part\n\nSecond part\n\nThird part\n\nFourth part\n\nFifth part"
    )

    # Test 3: Sentences that can be split
    test_case(
        "Case 3: Can split at sentence boundaries",
        "First paragraph\n\nSecond paragraph\n\nThird paragraph",
        "This is sentence one. This is sentence two. This is sentence three. This is sentence four. This is sentence five."
    )

    # Test 4: Real world example - Spanish
    test_case(
        "Case 4: Real world Spanish translation",
        "Chapter 1\n\nChapter 2\n\nChapter 3",
        "Capítulo 1. Este es el primer capítulo. Contiene mucha información. Capítulo 2. Este es el segundo capítulo. También tiene contenido importante. Capítulo 3. El último capítulo."
    )

    print("\n" + "="*70)
    print("DEMONSTRATION COMPLETED")
    print("="*70)
    print("\nThese improvements handle:")
    print("  1. Missing line breaks (adds \\n\\n between paragraphs)")
    print("  2. Too many segments (merges intelligently)")
    print("  3. Sentence boundary detection (splits at .!? marks)")
    print("  4. Multi-language support (English, Spanish, Chinese, Japanese, etc.)")


if __name__ == '__main__':
    main()

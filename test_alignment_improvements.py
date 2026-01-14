#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Test script to demonstrate alignment improvements
"""
import sys
import os

# Add current directory to path
sys.path.insert(0, os.path.dirname(__file__))

from lib.cache import Paragraph


def test_case(name, original, translation, separator='\n\n'):
    """Test a specific alignment case"""
    print(f"\n{'='*60}")
    print(f"Test: {name}")
    print(f"{'='*60}")

    p = Paragraph(
        id=0,
        md5='test',
        raw='',
        original=original,
        translation=translation
    )

    print(f"Original parts: {len(original.split(separator))}")
    print(f"Original:\n{original}\n")

    print(f"Translation parts (before): {len(translation.split(separator))}")
    print(f"Translation (before):\n{translation}\n")

    print(f"Aligned before: {p.is_alignment(separator)}")

    # Apply alignment
    p.do_aligment(separator)

    print(f"\nTranslation parts (after): {len(p.translation.split(separator))}")
    print(f"Translation (after):\n{p.translation}\n")

    print(f"Aligned after: {p.is_alignment(separator)}")

    if p.is_alignment(separator):
        print("✅ SUCCESS: Alignment fixed!")
    else:
        print("⚠️  WARNING: Still not aligned")


def main():
    print("="*60)
    print("ALIGNMENT IMPROVEMENT TESTS")
    print("="*60)

    # Test 1: Missing empty lines (original behavior should handle this)
    test_case(
        "Missing empty lines",
        "First paragraph\n\nSecond paragraph\n\nThird paragraph",
        "Primera oración\nSegunda oración\nTercera oración"
    )

    # Test 2: Too many parts (need merge)
    test_case(
        "Too many parts - need merge",
        "First paragraph\n\nSecond paragraph\n\nThird paragraph",
        "First part\n\nSecond part\n\nThird part\n\nFourth part\n\nFifth part"
    )

    # Test 3: Sentences that can be split
    test_case(
        "Can split at sentence boundaries",
        "First paragraph\n\nSecond paragraph\n\nThird paragraph",
        "This is sentence one. This is sentence two. This is sentence three. This is sentence four."
    )

    # Test 4: Already aligned (should not change)
    test_case(
        "Already aligned",
        "First paragraph\n\nSecond paragraph\n\nThird paragraph",
        "Primera parte\n\nSegunda parte\n\nTercera parte"
    )

    # Test 5: Chinese/Japanese punctuation
    test_case(
        "Asian language punctuation",
        "First paragraph\n\nSecond paragraph\n\nThird paragraph",
        "这是第一句。这是第二句。这是第三句。"
    )

    print("\n" + "="*60)
    print("TESTS COMPLETED")
    print("="*60)


if __name__ == '__main__':
    main()

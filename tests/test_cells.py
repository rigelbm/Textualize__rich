from __future__ import annotations

import string

import pytest

from rich import cells
from rich.cells import _is_single_cell_widths, cell_len, chop_cells


def test_cell_len_long_string():
    # Long strings don't use cached cell length implementation
    assert cells.cell_len("abc" * 200) == 3 * 200
    # Boundary case
    assert cells.cell_len("a" * 512) == 512


def test_cell_len_short_string():
    # Short strings use cached cell length implementation
    assert cells.cell_len("abc" * 100) == 3 * 100
    # Boundary case
    assert cells.cell_len("a" * 511) == 511


def test_set_cell_size():
    assert cells.set_cell_size("foo", 0) == ""
    assert cells.set_cell_size("f", 0) == ""
    assert cells.set_cell_size("", 0) == ""
    assert cells.set_cell_size("😽😽", 0) == ""
    assert cells.set_cell_size("foo", 2) == "fo"
    assert cells.set_cell_size("foo", 3) == "foo"
    assert cells.set_cell_size("foo", 4) == "foo "
    assert cells.set_cell_size("😽😽", 4) == "😽😽"
    assert cells.set_cell_size("😽😽", 3) == "😽 "
    assert cells.set_cell_size("😽😽", 2) == "😽"
    assert cells.set_cell_size("😽😽", 1) == " "
    assert cells.set_cell_size("😽😽", 5) == "😽😽 "


def test_set_cell_size_infinite():
    for size in range(38):
        assert (
            cells.cell_len(
                cells.set_cell_size(
                    "เป็นเกมที่ต้องมีความอดทนมากที่สุดตั้งเเต่เคยเล่นมา", size
                )
            )
            == size
        )


def test_chop_cells():
    """Simple example of splitting cells into lines of width 3."""
    text = "abcdefghijk"
    assert chop_cells(text, 3) == ["abc", "def", "ghi", "jk"]


def test_chop_cells_double_width_boundary():
    """The available width lies within a double-width character."""
    text = "ありがとう"
    assert chop_cells(text, 3) == ["あ", "り", "が", "と", "う"]


def test_chop_cells_mixed_width():
    """Mixed single and double-width characters."""
    text = "あ1り234が5と6う78"
    assert chop_cells(text, 3) == ["あ1", "り2", "34", "が5", "と6", "う7", "8"]


def test_is_single_cell_widths() -> None:
    # Check _is_single_cell_widths reports correctly
    for character in string.printable:
        if ord(character) >= 32:
            assert _is_single_cell_widths(character)

    BOX = "┌─┬┐│ ││├─┼┤│ ││├─┼┤├─┼┤│ ││└─┴┘"

    for character in BOX:
        assert _is_single_cell_widths(character)

    for character in "💩😽":
        assert not _is_single_cell_widths(character)

    for character in "わさび":
        assert not _is_single_cell_widths(character)


# Tests for grapheme cluster support (emoji with variation selectors and ZWJ sequences)


def test_variation_selector_down_arrow():
    """Down arrow without and with variation selector U+FE0F."""
    # Without variation selector: 1 cell (text presentation)
    assert cell_len("⬇") == 1
    # With variation selector U+FE0F: 2 cells (emoji presentation)
    assert cell_len("⬇️") == 2


def test_variation_selector_recycle():
    """Recycle symbol without and with variation selector U+FE0F."""
    # Without variation selector: 1 cell (text presentation)
    assert cell_len("♻") == 1
    # With variation selector U+FE0F: 2 cells (emoji presentation)
    assert cell_len("♻️") == 2


def test_variation_selector_multiple_chars():
    """Mixed characters with and without variation selectors."""
    # Mix of chars with and without variation selectors
    assert cell_len("♻♻️") == 3  # 1 (text) + 2 (emoji presentation)
    assert cell_len("⬇⬇️") == 3  # 1 (text) + 2 (emoji presentation)


def test_zero_width_joiner_emoji():
    """Emoji with zero-width joiner should be measured as single grapheme."""
    # Woman mechanic: woman + ZWJ + wrench = single 2-cell emoji
    female_mechanic = "👩\u200d🔧"
    assert cell_len(female_mechanic) == 2


def test_zero_width_joiner_emoji_in_text():
    """ZWJ emoji sequences within text."""
    female_mechanic = "👩\u200d🔧"
    # Single character before
    assert cell_len("a" + female_mechanic) == 3  # 1 + 2
    # Single character after
    assert cell_len(female_mechanic + "b") == 3  # 2 + 1
    # Both
    assert cell_len("a" + female_mechanic + "b") == 4  # 1 + 2 + 1


def test_zero_width_joiner_emoji_multiple():
    """Multiple ZWJ emoji sequences."""
    female_mechanic = "👩\u200d🔧"
    # Multiple female mechanics
    assert cell_len(female_mechanic * 2) == 4  # 2 + 2
    assert cell_len(female_mechanic * 3) == 6  # 2 + 2 + 2


def test_variation_selector_with_ascii():
    """Variation selector emoji mixed with ASCII text."""
    # Text with variation selector emoji
    assert cell_len("⬇️ text") == 7  # 2 (emoji) + 1 (space) + 4 (text)
    assert cell_len("♻️ recycle") == 10  # 2 (emoji) + 1 (space) + 7 (text)


def test_already_wide_emoji():
    """Emoji that are already wide without variation selectors."""
    # These should remain 2 cells
    assert cell_len("📌") == 2  # Pushpin
    assert cell_len("💚") == 2  # Green heart


def test_set_cell_size_with_variation_selector():
    """Test set_cell_size handles variation selector emoji correctly."""
    # Emoji with variation selector should be treated as 2 cells
    text = "⬇️"
    assert cells.set_cell_size(text, 2) == "⬇️"
    assert cells.set_cell_size(text, 3) == "⬇️ "
    assert cells.set_cell_size(text, 1) == " "  # Can't fit, use space


def test_set_cell_size_with_zwj_emoji():
    """Test set_cell_size handles ZWJ emoji correctly."""
    female_mechanic = "👩\u200d🔧"
    assert cells.set_cell_size(female_mechanic, 2) == female_mechanic
    assert cells.set_cell_size(female_mechanic, 3) == female_mechanic + " "
    assert cells.set_cell_size(female_mechanic, 1) == " "  # Can't fit, use space


def test_chop_cells_with_variation_selector():
    """Test chop_cells handles variation selector emoji correctly."""
    # Text with variation selector emojis
    text = "⬇️⬇️⬇️"  # 3 emojis, each 2 cells = 6 cells total
    lines = chop_cells(text, 4)
    # Should split to fit within width
    assert len(lines) >= 2  # At least 2 lines needed

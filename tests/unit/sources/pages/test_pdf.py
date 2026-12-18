"""Tests for ``pyvalue.sources.pages.pdf``: a PDF as the lines a reader sees.

Author: Emre Tezel
"""

from collections.abc import Callable, Sequence

import pytest

from pyvalue.sources import PageNotReadableError, SourceError
from pyvalue.sources.pages import PageLine, pdf_lines
from pyvalue.sources.pages.pdf import readable

# Builds a small PDF of one page out of lines of text (``conftest.make_pdf``).
type MakePdf = Callable[[Sequence[str]], bytes]


def test_a_pdf_is_read_into_its_lines(make_pdf: MakePdf) -> None:
    """A row of a statement is a line of words and numbers; no table, no tag."""
    body = make_pdf(["Alpha Corp", "Total revenue $ 1,000 (900)", "Interest expense (25) (20)"])

    assert pdf_lines(body, "sample.pdf") == (
        PageLine(1, "Alpha Corp"),
        PageLine(2, "Total revenue $ 1,000 (900)"),
        PageLine(3, "Interest expense (25) (20)"),
    )


def test_an_empty_line_is_left_out_and_the_numbers_stay_without_a_gap(make_pdf: MakePdf) -> None:
    """A line is named by its number, so a blank one takes none."""
    lines = pdf_lines(make_pdf(["First", "", "   ", "Second"]), "sample.pdf")

    assert [(line.number, line.text) for line in lines] == [(1, "First"), (2, "Second")]


def test_runs_of_spaces_are_one_space(make_pdf: MakePdf) -> None:
    """A PDF sets its columns with spaces; a number is searched for as printed."""
    (line,) = pdf_lines(make_pdf(["Total revenue      1,000        900"]), "sample.pdf")

    assert line.text == "Total revenue 1,000 900"


def test_bytes_that_are_no_pdf_are_refused() -> None:
    """A page that cannot be read is an error a person can act on, never a crash."""
    with pytest.raises(SourceError, match=r"broken\.pdf cannot be read as a PDF"):
        pdf_lines(b"<html>Bad Gateway</html>", "broken.pdf")


def test_a_pdf_whose_text_is_noise_is_refused_with_its_own_error(make_pdf: MakePdf) -> None:
    """ADR 0070: fonts without a map of characters give control characters, not words."""
    noise = make_pdf(["\x01\x02\x03\x01\x04\x05\x01\x06", "\x07\x01\x08\x0e\x01\x0f"])

    with pytest.raises(PageNotReadableError, match="holds no text a program can read"):
        pdf_lines(noise, "noise.pdf")


def test_a_page_not_readable_is_a_source_error() -> None:
    """Whoever catches the sources' errors catches it too."""
    assert issubclass(PageNotReadableError, SourceError)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Total revenue 1,000\n900\n", True),
        ("", True),
        ("a\tb\r\nc\x0cd", True),
        # One control character in seven, as where a font's space has no character.
        ("79J?L?\x01>7L;\x01DEJ\x017D:\x01C7O", False),
        # One stray mark in a long text is not noise.
        ("Total revenue " * 20 + "\x01", True),
    ],
)
def test_text_is_noise_when_control_characters_stand_where_spaces_would(
    text: str, expected: bool
) -> None:
    """More than one control character in a hundred is the sign of a font without a map."""
    assert readable(text) is expected

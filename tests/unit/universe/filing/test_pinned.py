"""Tests for ``pyvalue.universe.filing.pinned``: the pinned filing's address, download and check.

No test here touches the network: the download is tested against a stand-in
fetch. The request itself is tested with ``pyvalue.sources``, which makes it.

Author: Emre Tezel
"""

from collections.abc import Callable
from pathlib import Path

import pytest

from pyvalue.sources import SourceError
from pyvalue.universe import FUNDS, FilingError
from pyvalue.universe.filing.pinned import download_filing, filing_address, read_pinned_filing

_CONTACT: str = "Sample Person sample@example.org"


def test_the_address_is_the_permanent_one_at_the_sec() -> None:
    """Registrant number without leading zeros, filing number without dashes.

    The number of a filing begins with the number of whoever sent it in, which
    for this fund is a filing agent and not the registrant. The address needs
    the registrant's.
    """
    (fund,) = FUNDS

    assert filing_address(fund) == (
        "https://www.sec.gov/Archives/edgar/data/930667/000100472626010092/primary_doc.xml"
    )


def test_a_download_is_kept_under_its_final_name(tmp_path: Path, nport_samples: Path) -> None:
    """The filing is asked for at its pinned address, with the contact string."""
    fund = FUNDS[0]
    destination = tmp_path / "data" / "sec" / fund.filing_file_name
    calls: list[tuple[str, str]] = []

    def fetch(url: str, user_agent: str) -> bytes:
        calls.append((url, user_agent))
        return (nport_samples / "URTH.xml").read_bytes()

    download_filing(fund, destination, _CONTACT, fetch)

    assert calls == [(filing_address(fund), _CONTACT)]
    assert destination.read_bytes() == (nport_samples / "URTH.xml").read_bytes()
    assert sorted(path.name for path in destination.parent.iterdir()) == [fund.filing_file_name]


def _another_funds_filing(samples: Path) -> bytes:
    """Return the sample filing as another fund would have filed it."""
    text = (samples / "URTH.xml").read_text(encoding="utf-8")
    assert "<seriesId>S000035395</seriesId>" in text
    return text.replace(
        "<seriesId>S000035395</seriesId>", "<seriesId>S000099999</seriesId>"
    ).encode("utf-8")


@pytest.mark.parametrize(
    "answer",
    [
        pytest.param(_another_funds_filing, id="the filing of another fund"),
        pytest.param(
            lambda samples: (samples / "README.md").read_bytes(), id="something that is no filing"
        ),
    ],
)
def test_an_answer_that_is_not_the_pinned_filing_is_not_kept(
    tmp_path: Path, nport_samples: Path, answer: Callable[[Path], bytes]
) -> None:
    """An error page or a wrong document must never get the filing's name.

    It is checked before anything is written (ADR 0047), so not even the
    folder is made.
    """
    fund = FUNDS[0]
    destination = tmp_path / "sec" / fund.filing_file_name

    def fetch(url: str, user_agent: str) -> bytes:
        return answer(nport_samples)

    with pytest.raises(
        FilingError, match="did not return the pinned URTH filing; nothing was kept"
    ):
        download_filing(fund, destination, _CONTACT, fetch)

    assert not destination.parent.exists()


def test_a_failed_fetch_leaves_nothing_behind(tmp_path: Path) -> None:
    """The fetch's own error passes through, and no file or folder is made."""
    fund = FUNDS[0]
    destination = tmp_path / "sec" / fund.filing_file_name

    def fetch(url: str, user_agent: str) -> bytes:
        raise SourceError("cannot download: no network")

    with pytest.raises(SourceError, match="no network"):
        download_filing(fund, destination, _CONTACT, fetch)

    assert not destination.parent.exists()


def test_a_folder_that_cannot_be_made_is_reported(tmp_path: Path, nport_samples: Path) -> None:
    """A file where the folder should be is a condition to report, not a crash."""
    fund = FUNDS[0]
    blocker = tmp_path / "sec"
    blocker.write_text("a file where a folder is expected")

    def fetch(url: str, user_agent: str) -> bytes:
        return (nport_samples / "URTH.xml").read_bytes()

    with pytest.raises(SourceError, match=r"cannot save .*URTH_0001004726-26-010092\.xml"):
        download_filing(fund, blocker / fund.filing_file_name, _CONTACT, fetch)


def test_a_file_that_is_the_pinned_filing_is_read(filings_dir: Path) -> None:
    """The sample filing carries the series id and the date of the pin."""
    (fund,) = FUNDS

    assert len(read_pinned_filing(filings_dir / fund.filing_file_name, fund)) == 31


def test_a_file_of_another_fund_is_refused(filings_dir: Path) -> None:
    """A filing saved under the wrong name must not be loaded as that fund."""
    (fund,) = FUNDS
    path = filings_dir / fund.filing_file_name
    path.write_text(
        path.read_text(encoding="utf-8").replace(
            "<seriesId>S000035395</seriesId>", "<seriesId>S000099999</seriesId>"
        ),
        encoding="utf-8",
    )

    with pytest.raises(
        FilingError, match="is not the pinned URTH filing: it states fund S000099999"
    ):
        read_pinned_filing(path, fund)


def test_a_file_for_another_holdings_date_is_refused(filings_dir: Path) -> None:
    """An older or newer filing of the right fund is still not the pinned one."""
    (fund,) = FUNDS
    path = filings_dir / fund.filing_file_name
    path.write_text(
        path.read_text(encoding="utf-8").replace(
            "<repPdDate>2026-08-31</repPdDate>", "<repPdDate>2026-05-31</repPdDate>"
        ),
        encoding="utf-8",
    )

    with pytest.raises(FilingError, match="holdings date 2026-05-31, where .* 2026-08-31"):
        read_pinned_filing(path, fund)


def test_a_file_that_is_no_filing_is_refused(tmp_path: Path) -> None:
    """The reader's own refusal passes through unchanged."""
    path = tmp_path / "page.xml"
    path.write_text("<html><body>Not found</body></html>", encoding="utf-8")

    with pytest.raises(FilingError, match="is not an N-PORT filing"):
        read_pinned_filing(path, FUNDS[0])

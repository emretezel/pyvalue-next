# pyvalue

A value-investing toolkit with a curated global stock universe, data-quality checks on fundamentals, and quality-at-a-reasonable-price screening.

> **Status: under construction.** This repository (`pyvalue-next`) is the ground-up successor to the original pyvalue (0.1.0). So far it can create its database and load the companies and securities of its stock universe. Financial statements come next: they are read from official public sources, such as the regulators' own filings, one source at a time, and checked before they are stored (`docs/adr/0038-official-sources-adapters-and-api-agents.md`). The QARP metrics and prices follow. It takes over the `pyvalue` name once its first phase is complete.

## Disclaimer

This project is provided for educational and informational purposes only and does not constitute investment, financial, legal, or tax advice. Outputs may be inaccurate, incomplete, or delayed and are provided "as is" without warranties of any kind. You are solely responsible for any investment decisions and outcomes based on this software; use at your own risk. Nothing here is an offer or solicitation to buy or sell any security, and past performance is not indicative of future results. Consult a licensed professional before making investment decisions.

## Installation

Requires Python 3.14 or newer and [uv](https://docs.astral.sh/uv/). The original pyvalue installs a package with the same name, so give this project its own environment.

```bash
conda create -n pyvalue-next python=3.14
conda activate pyvalue-next
UV_PROJECT_ENVIRONMENT="$CONDA_PREFIX" uv sync --locked --extra dev
```

This installs the exact dependency versions recorded in `uv.lock`. `python -m pip install -e ".[dev]"` also works without uv, but it resolves the newest versions the ranges in `pyproject.toml` allow.

## Usage

Create the database, or bring an existing one up to the latest schema:

```bash
pyvalue db migrate
```

The database is `data/pyvalue.db` in the folder you run the command from. `--db PATH` points it elsewhere. Running the command again is harmless: it applies only what is missing.

Fill the stock universe with the companies and securities held by one broad index fund, the iShares MSCI World ETF (URTH):

```bash
pyvalue universe load
```

The first run downloads the fund's holdings filing from the SEC into `data/sources/sec/funds/`. The SEC asks automated clients to identify themselves, so put your contact details into `private/config.toml` first; they are sent to the SEC only:

```toml
[sec]
user_agent = "Your Name your@email.address"
```

The command lists what it did not load in `data/reports/universe/`. Running it again adds nothing.

Download the yearly reports those companies filed with the SEC since 2016:

```bash
pyvalue sources download
```

Each report's tagged data is saved as one zip under `data/sources/sec/filings/`, in a folder named by the SEC's number for the company. Nothing is written to the database. The first run takes hours; `--limit 20` tries it on 20 companies. Running it again fetches only what is missing.

The design is described in [`docs/architecture.md`](docs/architecture.md), the tables in [`docs/database/`](docs/database/README.md), and the decisions behind both in [`docs/adr/`](docs/adr/).

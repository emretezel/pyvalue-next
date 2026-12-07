"""The fund's holdings filing: getting the pinned one, and reading it.

Which fund and which filing is in ``pyvalue.universe.funds``, the file that
is edited each quarter. What is here follows from it (ADR 0047):

- ``pinned`` knows where the pinned filing is at the SEC, gets it through
  ``pyvalue.sources``, and makes sure a file is that filing, before it is
  written and each time it is read.
- ``nport`` reads the SEC's form, which is the same for every fund.
- ``holdings`` defines the line the load reads, whatever the fund company,
  and what an adapter is.
- ``ishares`` is the adapter of one fund company (ADR 0044).

Author: Emre Tezel
"""

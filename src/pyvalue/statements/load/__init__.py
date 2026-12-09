"""The statements load: the SEC's saved reports into documents, facts and figures (ADR 0055).

Named as the universe load's parts are: ``reports`` reads one report's
figures (the first pass), with ``report_view`` for what its statements show,
``tags`` for which tag gives each figure, ``lines`` for what its lines give
a person to look at and ``net_interest`` for what its own sums say of the
sign of its net-interest line; ``years`` works out a company's fiscal years,
``signs`` turns a sign a report types reversed, ``company`` puts a company's
reports together (the newer report wins, the second pass, the checks),
``run`` writes every company in one unit of work, and ``result`` is what a
load reports.

Author: Emre Tezel
"""

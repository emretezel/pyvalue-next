"""The statements load: the SEC's saved reports into documents, facts and figures (ADR 0055).

Named as the universe load's parts are: ``reports`` reads one report's
figures (the first pass), ``years`` works out a company's fiscal years,
``company`` puts a company's reports together (the newer report wins, the
second pass, the checks), ``run`` writes every company in one unit of work,
and ``result`` is what a load reports.

Author: Emre Tezel
"""

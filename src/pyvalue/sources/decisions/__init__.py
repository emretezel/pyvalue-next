"""The decisions files of the sources, each with its reader beside it.

A decision is a row of a committed file: what code cannot work out, or gets
wrong, and a person has looked into. A file and its reader carry the same
name (ADR 0047): ``identifier.py`` reads ``identifier.csv``. The files are shipped inside
the package, so an installed copy takes the same decisions.

Author: Emre Tezel
"""

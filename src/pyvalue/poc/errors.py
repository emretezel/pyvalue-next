"""The errors of the proof of concept.

Author: Emre Tezel
"""

from pyvalue.errors import PyvalueError


class PocError(PyvalueError):
    """The trial could not run: a file it reads or writes is not what it should be."""

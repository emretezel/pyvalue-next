"""The second trial's own error (ADR 0139).

Author: Emre Tezel
"""

from pyvalue.errors import PyvalueError


class Poc2Error(PyvalueError):
    """The second trial could not run: a company it is asked for or a file is not what it needs."""

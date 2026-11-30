"""The errors of the fundamentals component.

Author: Emre Tezel
"""

from pyvalue.errors import PyvalueError


class FundamentalsError(PyvalueError):
    """A payload or a report could not be kept, or the corrections file is invalid."""

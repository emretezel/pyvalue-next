"""The errors of the statements component.

Author: Emre Tezel
"""

from pyvalue.errors import PyvalueError


class StatementsError(PyvalueError):
    """The statements could not be loaded, or a file they are made with could not be read."""

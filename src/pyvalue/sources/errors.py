"""The errors of the sources component.

Author: Emre Tezel
"""

from pyvalue.errors import PyvalueError


class SourceError(PyvalueError):
    """A source could not be asked, or what it gave could not be read or kept."""


class NotAtSourceError(SourceError):
    """The source answered that it has no document at the address.

    It is told apart from every other failure because it is an answer, not a
    fault: asking again gives the same, so a download does not retry it.
    """


class SavedFileChangedError(SourceError):
    """A saved file is not the file the download saved: its checksum differs.

    It stops a load rather than being reported and passed over (ADR 0041):
    something changed what is on disk, and nothing read from it can be
    trusted until the file is downloaded again.
    """

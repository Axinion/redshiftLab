"""Expected failures exposed as clear CLI errors."""


class RedshiftLabError(Exception):
    """A configuration, schema, provenance, or acquisition error."""


class PhaseBoundaryError(RedshiftLabError):
    """An operation belongs to an unauthorized later implementation phase."""


class InvalidResponseError(RedshiftLabError):
    """A bounded non-data response retained for acquisition diagnostics."""

    def __init__(self, message: str, body: bytes, content_type: str):
        super().__init__(message)
        self.body = body
        self.content_type = content_type

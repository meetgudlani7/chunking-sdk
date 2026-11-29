class ChunkForgeError(ValueError):
    """Base error with a stable, machine-readable code."""

    code = "unprocessable_document"


class UnsupportedFormat(ChunkForgeError):
    code = "unsupported_format"


class InvalidConfiguration(ChunkForgeError):
    code = "invalid_configuration"


class ResourceLimit(ChunkForgeError):
    code = "resource_limit"

"""Safe document-processing errors suitable for generic API responses."""


class DocumentProcessingError(Exception):
    """Expected processing failure carrying only a safe response code."""

    def __init__(self, status_code: int, code: str) -> None:
        super().__init__(code)
        self.status_code = status_code
        self.code = code
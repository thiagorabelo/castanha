class DomainError(Exception):
    """A business rule refused the action; the API turns it into `{code, message}`."""

    def __init__(self, status, code, message):
        super().__init__(code)
        self.status = status
        self.code = code
        self.message = message

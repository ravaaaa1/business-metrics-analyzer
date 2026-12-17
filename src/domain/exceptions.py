class DomainError(Exception):
    pass


class ValidationError(DomainError):
    def __init__(self, message, field=None):
        super().__init__(message)
        self.field = field


class NotFoundError(DomainError):
    pass


class ConflictError(DomainError):
    pass


class ExternalServiceError(DomainError):
    pass

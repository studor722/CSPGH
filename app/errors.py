"""Domain exceptions raised by services and mapped to HTTP status codes by API controllers."""


class UnknownIndicatorError(Exception):
    """Raised when a requested indicator code does not exist."""


class UnknownAlgorithmError(Exception):
    """Raised when a requested machine learning algorithm key does not exist."""


class InvalidQueryError(Exception):
    """Raised when query or model parameters violate domain rules."""

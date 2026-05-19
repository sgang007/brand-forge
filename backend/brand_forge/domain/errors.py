class BrandForgeError(Exception):
    """Base application error."""


class ValidationError(BrandForgeError):
    """Raised when domain input is invalid."""


class AuthenticationError(BrandForgeError):
    """Raised when credentials or tokens are invalid."""


class InsufficientCreditsError(BrandForgeError):
    """Raised when a tenant cannot pay for an operation."""


class PaymentVerificationError(BrandForgeError):
    """Raised when a payment webhook or signature is invalid."""


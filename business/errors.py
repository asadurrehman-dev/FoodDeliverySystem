class ServiceError(Exception):
    """A rule was broken; the message is safe to show to the user."""


class NotFound(ServiceError):
    """The thing does not exist (or the user is not allowed to know it exists)."""


class Forbidden(ServiceError):
    """The user is logged in but not allowed to do this."""

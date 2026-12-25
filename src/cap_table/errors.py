class CapTableError(Exception):
    """Base class for errors that the CLI can explain to the user."""


class InvalidInputError(CapTableError):
    """A supplied value breaks a business rule."""


class ConvergenceError(CapTableError):
    """The round did not settle within the iteration limit."""


class InsufficientSharesError(CapTableError):
    """A holder cannot transfer more shares than they own."""


class OrderingError(CapTableError):
    """Events or round steps are out of order."""

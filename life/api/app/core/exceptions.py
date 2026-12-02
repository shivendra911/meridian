"""
Core exceptions for Meridian Life Layer API and adapters.
"""

class LifeError(Exception):
    """Base exception for all Life layer operations."""
    pass


class PlaceflowAdapterError(LifeError):
    """Base exception for Placeflow anti-corruption adapter failures."""
    pass


class PlaceflowAuthError(PlaceflowAdapterError):
    """Raised when authentication with Placeflow fails (HTTP 401 or 403)."""
    pass


class PlaceflowUserNotFound(PlaceflowAdapterError):
    """Raised when a candidate record is not found in Placeflow (HTTP 404)."""
    pass


class PlaceflowUnavailable(PlaceflowAdapterError):
    """Raised when Placeflow is unreachable, timed out, or returns a 5xx error."""
    pass

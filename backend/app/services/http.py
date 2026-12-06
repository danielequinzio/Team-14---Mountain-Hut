from fastapi import Response


def no_cache(response: Response) -> None:
    """Dependency that tells browsers and proxies not to cache the response."""
    response.headers["Cache-Control"] = "no-store"

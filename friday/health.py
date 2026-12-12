"""FRIDAY's /health answer (week 19, deck 5): which build is running, and where.

Wire it into your server, for example in FastAPI:

    from friday.health import health

    @app.get("/health")
    def get_health():
        return health()

The version comes from the image itself: your Dockerfile turns the build's commit into a setting (see the README),
and the host sets FRIDAY_ENV to "staging" or "production" for each copy.
"""
import os


def health(environ=None):
    """{"ok": True, "version": <the commit this image was built from>, "env": <"staging" or "production">}.

    environ is a dictionary of settings; leave it out and it is os.environ, the real ones.
    No sign-in, no model call, no database: it must answer fast, even on a busy day.
    """
    if environ is None:
        environ = os.environ
    return {
        "ok": True,
        "version": environ.get("FRIDAY_VERSION", "unknown"),
        "env": environ.get("FRIDAY_ENV", "unknown"),
    }
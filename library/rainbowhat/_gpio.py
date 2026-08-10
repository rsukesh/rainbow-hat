"""Shared GPIO access and handler binding for Rainbow HAT drivers."""
from ._dependencies import require


GPIO = require('RPi.GPIO', 'python-rpi.gpio', 'python3-rpi.gpio')

_mode_setup = False


def setup_mode():
    """Select BCM pin numbering and silence GPIO warnings, once."""
    global _mode_setup

    if _mode_setup:
        return

    GPIO.setmode(GPIO.BCM)
    GPIO.setwarnings(False)
    _mode_setup = True


def bind_handler(setter, handler):
    """Bind a handler function, either directly or as a decorator.

    Called with a handler, the handler is bound immediately. Called without
    one, a decorator is returned so that the pattern::

        @thing.event()
        def handler():
            pass

    binds the decorated function.

    :param setter: Function called with the handler to bind it
    :param handler: Handler to bind, or None to return a decorator

    """
    if handler is None:
        def decorate(handler):
            setter(handler)
            return handler

        return decorate

    setter(handler)
    return handler

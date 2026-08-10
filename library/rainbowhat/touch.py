"""Rainbow HAT GPIO Touch Driver."""
import inspect
import logging

try:
    import RPi.GPIO as GPIO
except ImportError:
    raise ImportError("""This library requires the RPi.GPIO module.
Install with: sudo pip install RPi.GPIO""")


log = logging.getLogger(__name__)

PIN_A = 21
PIN_B = 20
PIN_C = 16

GPIO.setmode(GPIO.BCM)
GPIO.setwarnings(False)


def _accepts_pin_argument(handler):
    """Return True if handler can be called with both an index and a pin.

    Handlers are allowed to accept either just the button index, or the
    button index plus the GPIO pin number.

    """
    try:
        if hasattr(inspect, 'signature'):
            parameters = inspect.signature(handler).parameters.values()
            positional = [
                parameter for parameter in parameters
                if parameter.kind in (parameter.POSITIONAL_ONLY, parameter.POSITIONAL_OR_KEYWORD)
            ]
            if any(parameter.kind == parameter.VAR_POSITIONAL for parameter in parameters):
                return True
        else:  # Python 2
            argspec = inspect.getargspec(handler)
            if argspec.varargs is not None:
                return True
            positional = argspec.args
            if inspect.ismethod(handler):
                positional = positional[1:]

        return len(positional) > 1
    except (TypeError, ValueError):
        # Builtins and other objects without an introspectable signature.
        return True


class Button(object):
    """Represent GPIO Button."""

    def __init__(self, index, gpio_pin):
        """Initialise GPIO Button."""
        object.__init__(self)
        self.pressed = False
        self._on_press_handler = None
        self._on_release_handler = None
        self._gpio_pin = gpio_pin
        self._index = index
        self._is_setup = False

    def setup(self):
        """Set up the GPIO button."""
        if self._is_setup:
            return

        GPIO.setup(self._gpio_pin, GPIO.IN, pull_up_down=GPIO.PUD_UP)
        GPIO.add_event_detect(self._gpio_pin, GPIO.BOTH, bouncetime=1, callback=self._handle_button)
        self._is_setup = True

    def _call_handler(self, handler):
        """Call a bound handler, logging any exception it raises.

        RPi.GPIO runs callbacks in its own thread and discards exceptions,
        so they are logged here to avoid failures passing unnoticed.

        """
        try:
            if _accepts_pin_argument(handler):
                handler(self._index, self._gpio_pin)
            else:
                handler(self._index)
        except Exception:
            log.exception("Unhandled exception in touch handler for button %s", self._index)

    def _handle_button(self, pin):
        self.pressed = GPIO.input(pin) != GPIO.HIGH

        if self.pressed and callable(self._on_press_handler):
            self._call_handler(self._on_press_handler)

        elif not self.pressed and callable(self._on_release_handler):
            self._call_handler(self._on_release_handler)

    def press(self, handler=None):
        """Bind a function to handle touch press."""
        self.setup()

        if handler is None:
            def decorate(handler):
                self._on_press_handler = handler

            return decorate

        self._on_press_handler = handler

    def release(self, handler=None):
        """Bind a funciton to handle touch release."""
        self.setup()

        if handler is None:
            def decorate(handler):
                self._on_release_handler = handler

            return decorate

        self._on_release_handler = handler


class Buttons(object):
    """Represent A, B and C GPIO Buttons."""

    A = Button(0, PIN_A)
    B = Button(1, PIN_B)
    C = Button(2, PIN_C)

    _all = [A, B, C]

    def __getitem__(self, key):
        return self._all[key]

    def press(self, handler=None):
        """Bind a function to handle touch press."""
        if handler is None:
            def decorate(handler):
                self.A.press(handler)
                self.B.press(handler)
                self.C.press(handler)

            return decorate

        self.A.press(handler)
        self.B.press(handler)
        self.C.press(handler)

    def release(self, handler=None):
        """Bind a function to handle touch release."""
        if handler is None:
            def decorate(handler):
                self.A.release(handler)
                self.B.release(handler)
                self.C.release(handler)

            return decorate

        self.A.release(handler)
        self.B.release(handler)
        self.C.release(handler)


Buttons = Buttons()

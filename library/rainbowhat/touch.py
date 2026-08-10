"""Rainbow HAT GPIO Touch Driver."""
from ._gpio import GPIO, bind_handler, setup_mode


PIN_A = 21
PIN_B = 20
PIN_C = 16

setup_mode()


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

    def _handle_button(self, pin):
        self.pressed = GPIO.input(pin) != GPIO.HIGH

        if self.pressed and callable(self._on_press_handler):
            try:
                self._on_press_handler(self._index, self._gpio_pin)
            except TypeError:
                self._on_press_handler(self._index)

        elif callable(self._on_release_handler):
            try:
                self._on_release_handler(self._index, self._gpio_pin)
            except TypeError:
                self._on_release_handler(self._index)

    def press(self, handler=None):
        """Bind a function to handle touch press."""
        self.setup()

        def set_handler(handler):
            self._on_press_handler = handler

        return bind_handler(set_handler, handler)

    def release(self, handler=None):
        """Bind a funciton to handle touch release."""
        self.setup()

        def set_handler(handler):
            self._on_release_handler = handler

        return bind_handler(set_handler, handler)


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
        def set_handler(handler):
            for button in self._all:
                button.press(handler)

        return bind_handler(set_handler, handler)

    def release(self, handler=None):
        """Bind a function to handle touch release."""
        def set_handler(handler):
            for button in self._all:
                button.release(handler)

        return bind_handler(set_handler, handler)


Buttons = Buttons()

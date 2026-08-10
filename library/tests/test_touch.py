"""Tests for the GPIO touch button driver."""
from importlib import import_module

import pytest


@pytest.fixture
def touch():
    """Return the touch module.

    rainbowhat/__init__ rebinds the name "touch" to the Buttons singleton, so
    the module is imported explicitly here.
    """
    return import_module('rainbowhat.touch')


@pytest.fixture
def button(touch):
    """Return a single un-setup Button."""
    return touch.Button(0, touch.PIN_A)


@pytest.fixture
def buttons(touch):
    """Return the Buttons singleton with all buttons reset to un-setup."""
    buttons = touch.Buttons
    for single in buttons._all:
        single._is_setup = False
        single._on_press_handler = None
        single._on_release_handler = None
    return buttons


def press(button, gpio, pressed=True):
    """Simulate a GPIO edge on the button's pin."""
    gpio.input.return_value = gpio.LOW if pressed else gpio.HIGH
    button._handle_button(button._gpio_pin)


def test_setup_registers_event_detect_once(button, touch, gpio):
    button.setup()

    gpio.setup.assert_called_once_with(touch.PIN_A, gpio.IN, pull_up_down=gpio.PUD_UP)
    assert gpio.add_event_detect.call_count == 1

    button.setup()

    assert gpio.add_event_detect.call_count == 1


def test_press_handler_is_called_with_index(button, gpio):
    calls = []

    button.press(lambda index: calls.append(index))
    press(button, gpio)

    assert button.pressed is True
    assert calls == [0]


def test_press_handler_is_called_with_index_and_pin(button, touch, gpio):
    calls = []

    button.press(lambda index, pin: calls.append((index, pin)))
    press(button, gpio)

    assert calls == [(0, touch.PIN_A)]


def test_press_can_be_used_as_a_decorator(button, gpio):
    calls = []

    @button.press()
    def handler(index):
        calls.append(index)

    press(button, gpio)

    assert calls == [0]


def test_release_handler_is_called_on_release(button, gpio):
    calls = []

    button.release(lambda index: calls.append(index))
    press(button, gpio, pressed=False)

    assert button.pressed is False
    assert calls == [0]


def test_release_can_be_used_as_a_decorator(button, gpio):
    calls = []

    @button.release()
    def handler(index):
        calls.append(index)

    press(button, gpio, pressed=False)

    assert calls == [0]


def test_press_falls_through_to_release_handler_when_no_press_handler(button, gpio):
    # _handle_button only dispatches to the press handler when one is bound,
    # otherwise a press also reaches the release handler.
    calls = []

    button.release(lambda index: calls.append(index))
    press(button, gpio)

    assert calls == [0]


def test_handle_button_without_handlers_is_a_noop(button, gpio):
    press(button, gpio)

    assert button.pressed is True


def test_buttons_are_indexable(buttons, touch):
    assert [single._gpio_pin for single in (buttons[0], buttons[1], buttons[2])] == [
        touch.PIN_A, touch.PIN_B, touch.PIN_C]


def test_buttons_press_binds_all_buttons(buttons, gpio):
    calls = []

    buttons.press(lambda index: calls.append(index))
    for single in buttons._all:
        press(single, gpio)

    assert calls == [0, 1, 2]


def test_buttons_press_decorator_binds_all_buttons(buttons, gpio):
    calls = []

    @buttons.press()
    def handler(index):
        calls.append(index)

    for single in buttons._all:
        press(single, gpio)

    assert calls == [0, 1, 2]


def test_buttons_release_binds_all_buttons(buttons, gpio):
    calls = []

    buttons.release(lambda index: calls.append(index))
    for single in buttons._all:
        press(single, gpio, pressed=False)

    assert calls == [0, 1, 2]


def test_buttons_release_decorator_binds_all_buttons(buttons, gpio):
    calls = []

    @buttons.release()
    def handler(index):
        calls.append(index)

    for single in buttons._all:
        press(single, gpio, pressed=False)

    assert calls == [0, 1, 2]

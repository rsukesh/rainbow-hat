"""Tests for the GPIO lights driver."""
from importlib import import_module

import mock
import pytest


@pytest.fixture
def lights_module():
    """Return the lights module.

    rainbowhat/__init__ rebinds the name "lights" to the Lights singleton, so
    the module is imported explicitly here.
    """
    return import_module('rainbowhat.lights')


@pytest.fixture
def light(lights_module):
    """Return a single un-setup Light."""
    return lights_module.Light(lights_module.RED)


@pytest.fixture
def lights(lights_module):
    """Return the Lights singleton with all lights reset to un-setup."""
    lights = lights_module.Lights
    for single in lights._all:
        single._is_setup = False
        single.state = False
    return lights


def test_write_sets_up_pin_on_first_use_only(light, lights_module, gpio):
    light.write(True)

    gpio.setup.assert_called_once_with(lights_module.RED, gpio.OUT, initial=gpio.LOW)

    gpio.setup.reset_mock()
    light.write(False)

    gpio.setup.assert_not_called()


def test_on_and_off_drive_the_pin(light, lights_module, gpio):
    light.on()

    assert light.state == gpio.HIGH
    gpio.output.assert_called_with(lights_module.RED, gpio.HIGH)

    light.off()

    assert light.state == gpio.LOW
    gpio.output.assert_called_with(lights_module.RED, gpio.LOW)


def test_toggle_inverts_state(light, gpio):
    light.toggle()
    assert light.state == gpio.HIGH

    light.toggle()
    assert light.state == gpio.LOW


def test_all_sets_every_light(lights, lights_module, gpio):
    lights.all(1)

    assert gpio.output.call_args_list == [
        mock.call(lights_module.RED, gpio.HIGH),
        mock.call(lights_module.GREEN, gpio.HIGH),
        mock.call(lights_module.BLUE, gpio.HIGH),
    ]


def test_all_with_zero_turns_lights_off(lights, gpio):
    lights.all(0)

    for single in lights._all:
        assert single.state == gpio.LOW


def test_rgb_sets_lights_individually(lights, gpio):
    lights.rgb(1, 0, 1)

    assert [single.state for single in lights._all] == [gpio.HIGH, gpio.LOW, gpio.HIGH]


def test_lights_are_indexable(lights, lights_module):
    assert lights[0] is lights.red
    assert lights[1] is lights.green
    assert lights[2] is lights.blue
    assert lights[0]._gpio_pin == lights_module.RED

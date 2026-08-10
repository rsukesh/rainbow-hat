"""Tests for the top level rainbowhat package wiring."""
from importlib import import_module


def test_package_exposes_each_device():
    import rainbowhat

    assert isinstance(rainbowhat.display, import_module('rainbowhat.alphanum4').AlphaNum4)
    assert isinstance(rainbowhat.weather, import_module('rainbowhat.bmp280').bmp280)
    assert rainbowhat.touch is import_module('rainbowhat.touch').Buttons
    assert rainbowhat.lights is import_module('rainbowhat.lights').Lights
    assert rainbowhat.rainbow is import_module('rainbowhat.apa102')


def test_package_has_a_version():
    import rainbowhat

    assert rainbowhat.__version__

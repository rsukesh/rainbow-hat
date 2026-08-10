"""Test fixtures providing fake Raspberry Pi hardware modules.

The rainbowhat modules talk to RPi.GPIO and smbus at import time, so fake
implementations are installed into sys.modules before any test imports them.
"""
import sys

import mock
import pytest


class GPIO(mock.MagicMock):
    """Fake RPi.GPIO module."""

    BCM = 11
    BOARD = 10
    OUT = 0
    IN = 1
    PUD_OFF = 20
    PUD_DOWN = 21
    PUD_UP = 22
    RISING = 31
    FALLING = 32
    BOTH = 33
    LOW = 0
    HIGH = 1
    RPI_REVISION = 3


class SMBus(mock.MagicMock):
    """Fake smbus.SMBus instance."""

    def read_byte_data(self, address, register):
        return 0

    def read_word_data(self, address, register):
        return 0

    def write_byte_data(self, address, register, value):
        pass

    def write_i2c_block_data(self, address, register, values):
        pass


def _install_fake_modules():
    gpio = GPIO()
    rpi = mock.MagicMock()
    rpi.GPIO = gpio
    smbus = mock.MagicMock()
    smbus.SMBus = SMBus

    sys.modules['RPi'] = rpi
    sys.modules['RPi.GPIO'] = gpio
    sys.modules['smbus'] = smbus

    return gpio


GPIO_MODULE = _install_fake_modules()


@pytest.fixture(autouse=True)
def gpio():
    """Return the fake GPIO module, with call history reset for each test."""
    GPIO_MODULE.reset_mock()
    return GPIO_MODULE


@pytest.fixture
def smbus():
    """Return a fake smbus.SMBus instance."""
    return SMBus()

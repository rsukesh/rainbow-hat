
__version__ = '0.1.0'

from . import apa102
from .bmp280 import bmp280
from .alphanum4 import AlphaNum4
from .touch import Buttons
from .lights import Lights
from . import buzzer
from sys import version_info

_PACKAGE_PREFIX = 'python-' if version_info[0] < 3 else 'python3-'


def _missing_dependency(name):
    package = _PACKAGE_PREFIX + name
    return ImportError("This library requires {}\nInstall with: sudo apt-get install {}".format(package, package))


try:
    import smbus
except ImportError:
    raise _missing_dependency('smbus')

try:
    import RPi.GPIO as GPIO
except ImportError:
    raise _missing_dependency('rpi.gpio')

_bus_id = 1 if GPIO.RPI_REVISION in (2, 3) else 0

try:
    bus = smbus.SMBus(_bus_id)
except IOError as e:
    raise IOError("Could not open i2c bus {}: {}\nCheck that i2c is enabled with: sudo raspi-config".format(_bus_id, e))

display = AlphaNum4(i2c=bus)
touch = Buttons
lights = Lights
weather = bmp280(bus)
rainbow = apa102


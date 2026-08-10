
__version__ = '0.1.0'

from . import apa102
from .bmp280 import bmp280
from .alphanum4 import AlphaNum4
from .touch import Buttons
from .lights import Lights
from . import buzzer
from ._dependencies import require
from ._gpio import GPIO

smbus = require('smbus', 'python-smbus', 'python3-smbus')

bus = None

if GPIO.RPI_REVISION == 2 or GPIO.RPI_REVISION == 3:
    bus = smbus.SMBus(1)
else:
    bus = smbus.SMBus(0)

display = AlphaNum4(i2c=bus)
touch = Buttons
lights = Lights
weather = bmp280(bus)
rainbow = apa102


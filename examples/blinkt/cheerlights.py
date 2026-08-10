#!/usr/bin/env python

import string
import struct
import time
from sys import exit

try:
    import requests
except ImportError:
    exit("This script requires the requests module\nInstall with: sudo pip install requests")

# import blinkt
from rainbowhat import rainbow as blinkt

blinkt.set_clear_on_exit()


URL = "https://api.thingspeak.com/channels/1417/field/2/last.json"


def hex_to_rgb(col_hex):
    try:
        col_hex = col_hex.strip().lstrip("#")
    except AttributeError:
        raise ValueError("Colour must be a string, got {!r}".format(col_hex))

    if len(col_hex) != 6 or not all(c in string.hexdigits for c in col_hex):
        raise ValueError("Invalid colour value: {}".format(col_hex))

    try:
        return struct.unpack("BBB", bytes.fromhex(col_hex))
    except AttributeError:
        return struct.unpack("BBB", col_hex.decode("hex"))


while True:
    try:
        response = requests.get(URL, timeout=2)
        response.raise_for_status()
        r, g, b = hex_to_rgb(response.json().get("field2"))
    except (requests.RequestException, ValueError) as e:
        print("Skipping update: {}".format(e))
        time.sleep(5)
        continue

    for i in range(blinkt.NUM_PIXELS):
        blinkt.set_pixel(i, r, g, b)

    blinkt.show()

    time.sleep(5)  # Be friendly to the API

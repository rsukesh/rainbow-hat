"""Tests for the HT16K33 backpack and 4 digit alphanumeric display drivers."""
import pytest

from rainbowhat import HT16K33
from rainbowhat.alphanum4 import DIGIT_VALUES, AlphaNum4


class FakeI2CDevice(object):
    """Minimal in-memory smbus stand-in recording display writes."""

    def __init__(self):
        self.block_writes = []
        self.byte_writes = []

    def write_i2c_block_data(self, address, register, values):
        self.block_writes.append((address, register, list(values)))

    def write_byte_data(self, address, register, value):
        self.byte_writes.append((address, register, value))


@pytest.fixture
def device():
    """Return a fake i2c device."""
    return FakeI2CDevice()


@pytest.fixture
def display(device):
    """Return an AlphaNum4 display bound to a fake i2c device."""
    return AlphaNum4(i2c=device)


def digits(display):
    """Return the display buffer as one 16 bit bitmask per digit."""
    return [
        display.buffer[pos * 2] | (display.buffer[pos * 2 + 1] << 8)
        for pos in range(4)
    ]


def test_begin_enables_oscillator_blinking_and_brightness(display, device):
    display.begin()

    registers = [register for _, register, _ in device.block_writes]
    assert registers == [
        HT16K33.HT16K33_SYSTEM_SETUP | HT16K33.HT16K33_OSCILLATOR,
        HT16K33.HT16K33_BLINK_CMD | HT16K33.HT16K33_BLINK_DISPLAYON | HT16K33.HT16K33_BLINK_OFF,
        HT16K33.HT16K33_CMD_BRIGHTNESS | 15,
    ]


def test_set_blink_rejects_unsupported_frequency(display):
    with pytest.raises(ValueError):
        display.set_blink(0x03)


@pytest.mark.parametrize('brightness', [-1, 16])
def test_set_brightness_out_of_range_raises(display, brightness):
    with pytest.raises(ValueError):
        display.set_brightness(brightness)


def test_set_led_sets_and_clears_a_single_bit(display):
    display.set_led(9, True)
    assert display.buffer[1] == 0b10

    display.set_led(9, False)
    assert display.buffer[1] == 0


@pytest.mark.parametrize('led', [-1, 128])
def test_set_led_out_of_range_raises(display, led):
    with pytest.raises(ValueError):
        display.set_led(led, True)


def test_clear_empties_the_buffer(display):
    display.print_str('8888')
    display.clear()

    assert set(display.buffer) == {0}


def test_write_display_sets_up_once_then_writes_every_byte(display, device):
    display.write_display()

    assert len(device.block_writes) == 3
    assert device.byte_writes == [(display._i2c_addr, i, 0) for i in range(16)]

    display.write_display()

    assert len(device.block_writes) == 3
    assert len(device.byte_writes) == 32


def test_show_writes_the_display(display, device):
    display.show()

    assert len(device.byte_writes) == 16


def test_set_digit_raw_splits_bitmask_over_two_bytes(display):
    display.set_digit_raw(1, 0xABCD)

    assert display.buffer[2] == 0xCD
    assert display.buffer[3] == 0xAB


@pytest.mark.parametrize('pos', [-1, 4])
def test_out_of_bounds_positions_are_ignored(display, pos):
    display.set_digit_raw(pos, 0xFFFF)
    display.set_decimal(pos, True)

    assert set(display.buffer) == {0}


def test_set_digit_uses_the_character_bitmask(display):
    display.set_digit(0, 'A')

    assert digits(display)[0] == DIGIT_VALUES['A']


def test_unknown_characters_are_blank(display):
    display.set_digit(0, '\x01')

    assert digits(display)[0] == 0


def test_set_decimal_toggles_the_decimal_point(display):
    display.set_digit(2, '1')
    display.set_decimal(2, True)

    assert digits(display)[2] == DIGIT_VALUES['1'] | (1 << 14)

    display.set_decimal(2, False)

    assert digits(display)[2] == DIGIT_VALUES['1']


def test_set_digit_with_decimal(display):
    display.set_digit(0, '1', decimal=True)

    assert digits(display)[0] == DIGIT_VALUES['1'] | (1 << 14)


def test_print_str_is_right_justified_by_default(display):
    display.print_str('AB')

    assert digits(display) == [0, 0, DIGIT_VALUES['A'], DIGIT_VALUES['B']]


def test_print_str_can_be_left_justified(display):
    display.print_str('AB', justify_right=False)

    assert digits(display) == [DIGIT_VALUES['A'], DIGIT_VALUES['B'], 0, 0]


def test_print_number_str_attaches_decimals_to_previous_digit(display):
    display.print_number_str('1.23')

    assert digits(display) == [
        0,
        DIGIT_VALUES['1'] | (1 << 14),
        DIGIT_VALUES['2'],
        DIGIT_VALUES['3'],
    ]


def test_print_number_str_shows_dashes_when_too_long(display):
    display.print_number_str('12345')

    assert digits(display) == [DIGIT_VALUES['-']] * 4


def test_print_float_fills_the_display_with_decimals(display):
    display.print_float(1.5)

    assert digits(display) == [
        DIGIT_VALUES['1'] | (1 << 14),
        DIGIT_VALUES['5'],
        DIGIT_VALUES['0'],
        DIGIT_VALUES['0'],
    ]


def test_print_hex_prints_uppercase_hex(display):
    display.print_hex(0x1AB)

    assert digits(display) == [0, DIGIT_VALUES['1'], DIGIT_VALUES['A'], DIGIT_VALUES['B']]


@pytest.mark.parametrize('value', [-1, 0x10000])
def test_print_hex_ignores_out_of_range_values(display, value):
    display.print_hex(value)

    assert set(display.buffer) == {0}

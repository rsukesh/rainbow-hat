"""Tests for the APA102 pixel driver."""
import mock
import pytest


@pytest.fixture
def apa102():
    """Return a freshly imported apa102 module with cleared state."""
    import importlib

    from rainbowhat import apa102

    importlib.reload(apa102)
    return apa102


def test_set_pixel_stores_rgb_and_keeps_brightness(apa102):
    apa102.set_pixel(0, 10, 20, 30)

    assert apa102.pixels[0] == [10, 20, 30, apa102.BRIGHTNESS]


def test_set_pixel_masks_values_to_a_byte(apa102):
    apa102.set_pixel(1, 256 + 5, -1, 300.9)

    assert apa102.pixels[1][0:3] == [5, 0xff, 300 & 0xff]


def test_set_pixel_converts_brightness_to_5_bits(apa102):
    apa102.set_pixel(2, 1, 2, 3, brightness=1.0)

    assert apa102.pixels[2][3] == 31

    apa102.set_pixel(2, 1, 2, 3, brightness=0.0)

    assert apa102.pixels[2][3] == 0


def test_set_pixel_out_of_range_raises(apa102):
    with pytest.raises(ValueError):
        apa102.set_pixel(apa102.NUM_PIXELS, 0, 0, 0)


def test_set_all_sets_every_pixel(apa102):
    apa102.set_all(1, 2, 3, brightness=0.5)

    assert apa102.pixels == [[1, 2, 3, int(31.0 * 0.5)]] * apa102.NUM_PIXELS


def test_set_brightness_applies_to_every_pixel(apa102):
    apa102.set_all(1, 2, 3)
    apa102.set_brightness(0.5)

    for pixel in apa102.pixels:
        assert pixel[3] == int(31.0 * 0.5)


@pytest.mark.parametrize('brightness', [-0.1, 1.1])
def test_set_brightness_out_of_range_raises(apa102, brightness):
    with pytest.raises(ValueError):
        apa102.set_brightness(brightness)


def test_clear_zeroes_colours_but_keeps_brightness(apa102):
    apa102.set_all(1, 2, 3, brightness=1.0)
    apa102.clear()

    assert apa102.pixels == [[0, 0, 0, 31]] * apa102.NUM_PIXELS


def test_show_sets_up_gpio_once(apa102, gpio):
    apa102.show()

    gpio.setmode.assert_called_once_with(gpio.BCM)
    gpio.setup.assert_called_once_with([apa102.DAT, apa102.CLK, apa102.CS], gpio.OUT)

    gpio.setup.reset_mock()
    apa102.show()

    gpio.setup.assert_not_called()


def test_show_brackets_output_with_chip_select(apa102, gpio):
    apa102.show()

    assert gpio.output.call_args_list[0] == mock.call(apa102.CS, 0)
    assert gpio.output.call_args_list[-1] == mock.call(apa102.CS, 1)


def test_show_clocks_out_each_pixel_in_bgr_order(apa102, gpio):
    apa102.clear()
    apa102.set_pixel(0, 0xff, 0x00, 0x00, brightness=1.0)
    apa102.show()

    data_bits = [
        int(bool(call[0][1]))
        for call in gpio.output.call_args_list
        if call[0][0] == apa102.DAT
    ]

    # One zero for the start of frame, then 4 bytes per pixel.
    first_pixel = data_bits[1:33]
    assert first_pixel[0:8] == [1] * 8     # 0b11100000 | 31 brightness
    assert first_pixel[8:16] == [0] * 8    # blue
    assert first_pixel[16:24] == [0] * 8   # green
    assert first_pixel[24:32] == [1] * 8   # red


def test_set_clear_on_exit_toggles_flag(apa102):
    apa102.set_clear_on_exit(False)
    assert apa102._clear_on_exit is False

    apa102.set_clear_on_exit()
    assert apa102._clear_on_exit is True


def test_exit_clears_pixels_when_enabled(apa102, gpio):
    apa102.set_all(255, 255, 255)
    apa102.set_clear_on_exit(True)

    apa102._exit()

    assert apa102.pixels == [[0, 0, 0, apa102.BRIGHTNESS]] * apa102.NUM_PIXELS
    gpio.cleanup.assert_called_once_with()


def test_exit_leaves_pixels_when_disabled(apa102, gpio):
    apa102.set_all(255, 255, 255)
    apa102.set_clear_on_exit(False)

    apa102._exit()

    assert apa102.pixels[0][0:3] == [255, 255, 255]
    gpio.cleanup.assert_called_once_with()

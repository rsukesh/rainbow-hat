"""Tests for the BMP280 weather sensor driver."""
from importlib import import_module

import pytest

# rainbowhat/__init__ rebinds the name "bmp280" to the class, so the module is
# imported explicitly here.
bmp280_module = import_module('rainbowhat.bmp280')
bmp280 = bmp280_module.bmp280


# Calibration values from the BMP280 datasheet worked example.
CALIBRATION = {
    bmp280_module.REGISTER_DIG_T1: 27504,
    bmp280_module.REGISTER_DIG_T2: 26435,
    bmp280_module.REGISTER_DIG_T3: 64536,   # -1000 signed
    bmp280_module.REGISTER_DIG_P1: 36477,
    bmp280_module.REGISTER_DIG_P2: 54851,   # -10685 signed
    bmp280_module.REGISTER_DIG_P3: 3024,
    bmp280_module.REGISTER_DIG_P4: 2855,
    bmp280_module.REGISTER_DIG_P5: 140,
    bmp280_module.REGISTER_DIG_P6: 65529,   # -7 signed
    bmp280_module.REGISTER_DIG_P7: 15500,
    bmp280_module.REGISTER_DIG_P8: 50936,   # -14600 signed
    bmp280_module.REGISTER_DIG_P9: 6000,
}

# Raw sample from the BMP280 datasheet worked example.
RAW_TEMPERATURE = 519888
RAW_PRESSURE = 415148


class FakeI2CBus(object):
    """Minimal in-memory smbus stand-in with a BMP280 register map."""

    def __init__(self, chip_id=0x58, raw_temperature=RAW_TEMPERATURE, raw_pressure=RAW_PRESSURE):
        self.words = dict(CALIBRATION)
        self.writes = []
        self.bytes = {
            bmp280_module.REGISTER_CHIPID: chip_id,
            bmp280_module.REGISTER_TEMPDATA_MSB: (raw_temperature >> 12) & 0xff,
            bmp280_module.REGISTER_TEMPDATA_LSB: (raw_temperature >> 4) & 0xff,
            bmp280_module.REGISTER_TEMPDATA_XLSB: (raw_temperature << 4) & 0xff,
            bmp280_module.REGISTER_PRESSDATA_MSB: (raw_pressure >> 12) & 0xff,
            bmp280_module.REGISTER_PRESSDATA_LSB: (raw_pressure >> 4) & 0xff,
            bmp280_module.REGISTER_PRESSDATA_XLSB: (raw_pressure << 4) & 0xff,
        }

    def read_byte_data(self, address, register):
        return self.bytes[register]

    def read_word_data(self, address, register):
        return self.words[register]

    def write_byte_data(self, address, register, value):
        self.writes.append((register, value))


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch):
    """Skip the setup delays baked into update()."""
    monkeypatch.setattr(bmp280_module.time, 'sleep', lambda seconds: None)


@pytest.fixture
def bus():
    """Return a fake i2c bus preloaded with sensor data."""
    return FakeI2CBus()


@pytest.fixture
def sensor(bus):
    """Return a bmp280 bound to a fake i2c bus."""
    return bmp280(bus)


@pytest.mark.parametrize('bad_bus', [None, object(), 'not-a-bus'])
def test_bus_must_implement_the_smbus_interface(bad_bus):
    with pytest.raises(TypeError):
        bmp280(bad_bus)


def test_signed_int_converts_twos_complement():
    assert bmp280_module.signed_int(0xffff) == -1
    assert bmp280_module.signed_int(0x8000) == -32768
    assert bmp280_module.signed_int(0x7fff) == 32767
    assert bmp280_module.signed_int(0xff, bits=8) == -1


def test_update_resets_and_configures_the_sensor(sensor, bus):
    sensor.update()

    assert bus.writes == [
        (bmp280_module.REGISTER_SOFTRESET, 0xB6),
        (bmp280_module.REGISTER_CONTROL, bmp280_module.CTRL_MEAS),
        (bmp280_module.REGISTER_CONFIG, bmp280_module.CONFIG),
    ]


def test_update_only_configures_the_sensor_once(sensor, bus):
    sensor.update()
    sensor.update()

    assert len(bus.writes) == 3


def test_update_reads_signed_calibration_values(sensor):
    sensor.update()

    assert sensor.dig_T1 == 27504
    assert sensor.dig_T3 == -1000
    assert sensor.dig_P6 == -7


def test_missing_sensor_raises_io_error():
    sensor = bmp280(FakeI2CBus(chip_id=0x00))

    with pytest.raises(IOError):
        sensor.update()


def test_temperature_matches_datasheet_example(sensor):
    assert sensor.temperature() == pytest.approx(25.08, abs=0.01)


def test_pressure_matches_datasheet_example(sensor):
    assert sensor.pressure() == pytest.approx(1006.53, abs=0.5)


def test_altitude_is_zero_when_qnh_matches_the_reading(sensor):
    # altitude() compares the hPa reading against qnh * 100, so a matching qnh
    # is the reading divided by 100.
    assert sensor.altitude(qnh=sensor.pressure() / 100.0) == pytest.approx(0, abs=0.01)


def test_altitude_rises_with_higher_qnh(sensor):
    reference = sensor.pressure() / 100.0

    assert sensor.altitude(qnh=reference * 1.01) > sensor.altitude(qnh=reference)


def test_readings_are_cached_between_calls(sensor):
    temperature = sensor.temperature()

    assert sensor._temperature == temperature
    assert sensor._pressure == sensor.pressure()


def test_custom_address_is_used_for_reads():
    class AddressRecordingBus(FakeI2CBus):
        def __init__(self):
            FakeI2CBus.__init__(self)
            self.addresses = set()

        def read_byte_data(self, address, register):
            self.addresses.add(address)
            return FakeI2CBus.read_byte_data(self, address, register)

    bus = AddressRecordingBus()
    bmp280(bus, addr=0x76).update()

    assert bus.addresses == {0x76}

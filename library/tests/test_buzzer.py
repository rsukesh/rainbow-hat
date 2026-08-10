"""Tests for the piezo buzzer driver."""
import importlib

import pytest


@pytest.fixture
def buzzer():
    """Return a freshly imported buzzer module with cleared state."""
    from rainbowhat import buzzer

    importlib.reload(buzzer)
    yield buzzer
    buzzer.clear_timeout()


def test_setup_configures_pwm_once(buzzer, gpio):
    buzzer.setup()

    gpio.setmode.assert_called_once_with(gpio.BCM)
    gpio.PWM.assert_called_once_with(buzzer.BUZZER, 1)
    buzzer.pwm.start.assert_called_once_with(50)

    gpio.PWM.reset_mock()
    buzzer.setup()

    gpio.PWM.assert_not_called()


def test_note_sets_frequency_and_drives_pin(buzzer, gpio):
    buzzer.note(440, duration=None)

    buzzer.pwm.ChangeFrequency.assert_called_once_with(440)
    assert gpio.setup.call_args[0] == (buzzer.BUZZER, gpio.OUT)


def test_note_without_duration_does_not_schedule_stop(buzzer):
    buzzer.note(440, duration=None)

    assert buzzer._timeout is None


def test_note_with_duration_schedules_stop(buzzer):
    buzzer.note(440, duration=10)

    assert buzzer._timeout is not None
    assert not buzzer._timeout.finished.is_set()


def test_note_replaces_pending_timeout(buzzer):
    buzzer.note(440, duration=10)
    first_timeout = buzzer._timeout

    buzzer.note(880, duration=10)

    assert first_timeout.finished.is_set()
    assert buzzer._timeout is not first_timeout


@pytest.mark.parametrize('frequency', [0, -1])
def test_note_rejects_non_positive_frequency(buzzer, frequency):
    with pytest.raises(ValueError):
        buzzer.note(frequency)


@pytest.mark.parametrize('duration', [0, -1])
def test_note_rejects_non_positive_duration(buzzer, duration):
    with pytest.raises(ValueError):
        buzzer.note(440, duration)


def test_midi_note_converts_note_number_to_frequency(buzzer):
    buzzer.midi_note(69, duration=None)

    buzzer.pwm.ChangeFrequency.assert_called_once_with(440)

    buzzer.pwm.ChangeFrequency.reset_mock()
    buzzer.midi_note(81, duration=None)

    frequency = buzzer.pwm.ChangeFrequency.call_args[0][0]
    assert frequency == pytest.approx(880)


def test_stop_silences_buzzer_and_clears_timeout(buzzer, gpio):
    buzzer.note(440, duration=10)
    timeout = buzzer._timeout

    buzzer.stop()

    assert timeout.finished.is_set()
    assert buzzer._timeout is None
    assert gpio.setup.call_args[0] == (buzzer.BUZZER, gpio.IN)


def test_clear_timeout_is_a_noop_without_a_pending_note(buzzer):
    buzzer.clear_timeout()

    assert buzzer._timeout is None

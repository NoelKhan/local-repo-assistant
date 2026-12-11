from greenhouse.rules import vent_state


def test_vent_opens_at_threshold():
    assert vent_state(29.0, False) is True


def test_vent_holds_inside_hysteresis_band():
    assert vent_state(28.0, True) is True
    assert vent_state(27.4, True) is False

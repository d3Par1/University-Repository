"""Unit tests for Battery and EnergyConfig — no dependencies, so no test doubles needed."""
import pytest

from uav_swarm.energy import Battery, EnergyConfig


def test_new_battery_is_full():
    battery = Battery()
    assert battery.level == 100.0
    assert battery.is_full is True
    assert battery.is_empty is False


@pytest.mark.parametrize("distance, expected", [(0, 100.0), (10, 95.0), (20, 90.0), (50, 75.0)])
def test_consumption_is_proportional_to_distance(distance, expected):
    # TC-AG-05: 0.5 % per unit of distance
    assert Battery().consume(distance, per_unit=0.5) == pytest.approx(expected)


def test_level_never_drops_below_zero():
    battery = Battery(level=1.0)
    battery.consume(10, per_unit=0.5)
    assert battery.level == 0.0
    assert battery.is_empty


def test_charge_is_capped_at_capacity():
    # TC-AG-07: 13 % + 9 steps x 10 % stops at 100 %, not 103 %
    battery = Battery(level=13.0)
    levels = [battery.charge(10.0) for _ in range(9)]
    assert levels == pytest.approx([23, 33, 43, 53, 63, 73, 83, 93, 100])
    assert max(levels) <= battery.capacity


@pytest.mark.parametrize("level", [-5, 120])
def test_level_outside_range_is_rejected(level):
    # TC-AG-09: the message names the parameter and the allowed range
    with pytest.raises(ValueError, match=r"level must be within 0\.\.100"):
        Battery(level=level)


@pytest.mark.parametrize("level", [0, 100])
def test_boundary_levels_are_accepted(level):
    assert Battery(level=level).level == level


def test_negative_distance_is_rejected():
    with pytest.raises(ValueError, match="distance must be non-negative"):
        Battery().consume(-1, per_unit=0.5)


def test_default_config_matches_agreed_values():
    config = EnergyConfig()
    assert isinstance(config, EnergyConfig)
    assert (config.consumption_per_unit, config.return_threshold, config.charge_rate, config.capacity) == \
           (0.5, 20.0, 10.0, 100.0)


@pytest.mark.parametrize("kwargs, message", [
    ({"capacity": 0}, "capacity must be positive"),
    ({"consumption_per_unit": -1}, "consumption_per_unit must be non-negative"),
    ({"return_threshold": 150}, "return_threshold must be within"),
    ({"charge_rate": 0}, "charge_rate must be positive"),
])
def test_invalid_config_is_rejected(kwargs, message):
    with pytest.raises(ValueError, match=message):
        EnergyConfig(**kwargs)


def test_config_is_immutable():
    with pytest.raises(AttributeError):
        EnergyConfig().return_threshold = 5

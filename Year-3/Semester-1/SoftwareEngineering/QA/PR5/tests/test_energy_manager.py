"""Unit tests for EnergyManager with its dependencies replaced by test doubles.

Navigator (story UAVS-18) is not implemented yet, so every test isolates the manager:
  * StubNavigator — stub, scripted positions and distances (state verification);
  * Mock(spec=Navigator) — mock, verifies the calls the manager makes (behaviour verification);
  * FakeEventLog — fake, working in-memory journal;
  * Mock(wraps=FakeEventLog()) — spy, records calls and still delegates to the fake.
"""
from unittest.mock import Mock, call

import pytest

from tests.doubles import FakeEventLog, StubNavigator
from uav_swarm.energy import Battery, EnergyManager, Navigator, State

BASE = (5.0, 5.0)
TARGET = (50.0, 5.0)


def make_manager(level=100.0, navigator=None, log=None):
    navigator = navigator if navigator is not None else Mock(spec=Navigator, position=(50.0, 50.0))
    log = log if log is not None else FakeEventLog()
    return EnergyManager(1, Battery(level), navigator, log, base=BASE)


def mock_navigator(position=(50.0, 50.0), step=2.0):
    navigator = Mock(spec=Navigator)
    navigator.position = position
    navigator.move.return_value = step
    return navigator


def test_assigning_a_target_starts_the_flight():
    navigator = mock_navigator()
    manager = make_manager(navigator=navigator)
    manager.assign_target(TARGET)
    assert manager.state is State.FLYING
    navigator.set_destination.assert_called_once_with(TARGET)


def test_idle_agent_neither_moves_nor_consumes():
    navigator = mock_navigator()
    manager = make_manager(level=60.0, navigator=navigator)
    for step in range(1, 6):
        manager.step(step)
    navigator.move.assert_not_called()
    assert manager.battery.level == 60.0


@pytest.mark.parametrize("level, expected_state", [
    (21.0, State.FLYING),
    (20.0, State.FLYING),       # exactly at the threshold: the mission continues
    (19.999, State.RETURNING),
    (19.0, State.RETURNING),
])
def test_return_threshold_boundary(level, expected_state):
    # TC-AG-06: the level is compared with 20 % at the start of the step
    navigator = mock_navigator()
    manager = make_manager(level=level, navigator=navigator)
    manager.assign_target((50.0, 90.0))
    manager.step(1)
    assert manager.state is expected_state
    if expected_state is State.RETURNING:
        assert navigator.set_destination.call_args == call(BASE)
    else:
        assert call(BASE) not in navigator.set_destination.call_args_list


def test_low_battery_is_logged_through_spy():
    spy = Mock(wraps=FakeEventLog())
    manager = make_manager(level=19.0, navigator=mock_navigator(), log=spy)
    manager.assign_target(TARGET)
    manager.step(3)
    spy.record.assert_any_call("low_battery", agent=1, step=3, level=19.0)
    assert spy.record.call_count == 1
    assert "low_battery" in spy._mock_wraps.events      # the spy still delegated to the real fake


def test_return_charge_and_resume_cycle():
    # TC-AG-07 replayed with a stub: (9; 5), 15 %, target (50; 5), base (5; 5)
    navigator = StubNavigator(start=(9.0, 5.0), route=[((7.0, 5.0), 2.0), (BASE, 2.0), ((7.0, 5.0), 2.0)])
    log = FakeEventLog()
    manager = make_manager(level=15.0, navigator=navigator, log=log)
    manager.assign_target(TARGET)

    levels, states = [], []
    for step in range(1, 13):
        manager.step(step)
        levels.append(manager.battery.level)
        states.append(manager.state)

    assert levels == pytest.approx([14, 13, 23, 33, 43, 53, 63, 73, 83, 93, 100, 99])
    assert states[0] is State.RETURNING and states[1] is State.CHARGING
    assert all(s is State.CHARGING for s in states[2:10])
    assert states[-1] is State.FLYING and navigator.destination == TARGET
    assert navigator.moves == 3                          # no movement while charging
    assert log.events == ["low_battery", "arrived_at_base", "charged"]


def test_new_target_while_returning_does_not_cancel_the_return():
    navigator = mock_navigator()
    manager = make_manager(level=10.0, navigator=navigator)
    manager.assign_target(TARGET)
    manager.step(1)
    manager.assign_target((80.0, 80.0))
    assert manager.state is State.RETURNING
    assert manager.mission_target == (80.0, 80.0)
    assert navigator.set_destination.call_args_list == [call(TARGET), call(BASE)]


def test_reaching_the_target_makes_the_agent_idle():
    navigator = StubNavigator(start=(10.0, 10.0), route=[((20.0, 10.0), 10.0)])
    log = FakeEventLog()
    manager = make_manager(navigator=navigator, log=log)
    manager.assign_target((20.0, 10.0))
    manager.step(1)
    assert manager.state is State.IDLE
    assert manager.mission_target is None
    assert manager.battery.level == pytest.approx(95.0)
    assert log.entries == [("target_reached", {"agent": 1, "step": 1})]


def test_depleted_battery_stops_the_agent():
    navigator = mock_navigator(step=2.0)
    log = FakeEventLog()
    manager = make_manager(level=0.5, navigator=navigator, log=log)
    manager.assign_target(TARGET)
    manager.step(1)
    assert manager.battery.is_empty
    assert manager.state is State.IDLE
    navigator.set_destination.assert_called_with(None)
    assert log.events == ["low_battery", "battery_depleted"]


def test_charging_without_a_mission_ends_idle():
    navigator = mock_navigator(position=BASE)
    manager = make_manager(level=95.0, navigator=navigator)
    manager.state = State.CHARGING
    manager.step(1)
    assert manager.state is State.IDLE
    assert manager.battery.is_full
    navigator.set_destination.assert_not_called()

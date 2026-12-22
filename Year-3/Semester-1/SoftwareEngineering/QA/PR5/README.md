# ПР5. Модульне тестування програмного коду

## 1. Обраний програмний модуль

Для модульного тестування обрано модуль uav_swarm/energy.py командного проєкту — керування енергією агента БПЛА (історія UAVS-19, яку розробляю я). Модуль витрачає заряд пропорційно пройденій відстані, на початку кожного кроку перевіряє поріг і повертає агента на базу, заряджає його та відновлює місію. Значення параметрів (0,5 % на одиницю відстані, поріг 20 %, зарядка 10 % за крок до 100 %) закривають дефекти вимог BR-AG-01 і UAVS-44, знайдені в практичній роботі № 4.

Таблиця 1.1 — Склад модуля

| Клас | Відповідальність |
|---|---|
| State | Стани агента: IDLE, FLYING, RETURNING, CHARGING |
| EnergyConfig | Незмінні параметри енергоспоживання з перевіркою допустимих значень |
| Battery | Рівень заряду: витрата, зарядка, межі 0–100 % |
| EnergyManager | Логіка станів: політ, повернення на базу, зарядка, продовження місії |
| Navigator, EventLog | Інтерфейси залежностей (Protocol): рух агента та журнал моделі |

EnergyManager залежить від навігатора, тобто від коду руху з історії UAVS-18, який розробляє інший учасник команди і який ще не реалізовано, та від журналу подій моделі. Тому модуль тестується ізольовано: обидві залежності в тестах замінено тестовими двійниками. Повний код модуля наведено в додатку А.

## 2. Інструменти

Таблиця 2.1 — Інструменти тестування

| Інструмент | Версія | Призначення |
|---|---|---|
| Python | 3.12.10 | Мова реалізації модуля |
| pytest | 9.2.0 | Фреймворк модульного тестування: тести-функції, assert, параметризація |
| unittest.mock | stdlib | Створення mock-об'єктів і шпигунів (spy) |
| pytest-cov / coverage.py | 7.1.0 / 7.17.0 | Вимірювання покриття рядків і гілок, звіти в терміналі та HTML |

Лістинг 1 — Налаштування pytest і coverage (pyproject.toml)

```
[project]
name = "uav-swarm-energy"
version = "0.1.0"
description = "Energy management of a UAV agent (story UAVS-19) with unit tests"
requires-python = ">=3.12"
 
[tool.pytest.ini_options]
testpaths = ["tests"]
pythonpath = ["."]
addopts = "-v"
 
[tool.coverage.run]
branch = true
source = ["uav_swarm"]
 
[tool.coverage.report]
show_missing = true
exclude_also = ["\\.\\.\\.$", "class .*\\(Protocol\\):"]
```

Покриття вимірюється з урахуванням гілок (branch = true). З підрахунку виключено тіла методів інтерфейсів Protocol (рядки «...»): вони не містять виконуваного коду.

## 3. Модульні тести

Тести розміщено в двох файлах: test_battery.py перевіряє класи без залежностей, test_energy_manager.py — EnergyManager із тестовими двійниками. Разом з параметризованими варіантами виконується 30 тестів. Граничні значення взято з тест-кейсів ПР3: поріг рівно 20 % і 19,999 % (TC-AG-06), повний цикл повернення та зарядки (TC-AG-07), некоректні параметри (TC-AG-09).

### 3.1. Типи перевірок assert

Таблиця 3.1 — Використані типи перевірок

| Тип перевірки | Приклад | Де використано |
|---|---|---|
| Рівність | assert battery.level == 100.0 | test_new_battery_is_full та ін. |
| Тотожність об'єкта | assert manager.state is State.FLYING | тести EnergyManager |
| Наближене порівняння дійсних чисел | pytest.approx(expected) | витрата заряду, цикл зарядки |
| Очікуваний виняток з текстом | with pytest.raises(ValueError, match=...) | некоректні рівень, відстань, конфігурація |
| Належність | assert call(BASE) not in ...call_args_list | поріг повернення, шпигун |
| Тип об'єкта | assert isinstance(config, EnergyConfig) | конфігурація за замовчуванням |
| Умова над колекцією | assert all(s is State.CHARGING for s in ...) | цикл зарядки |
| Перевірки викликів mock | .assert_called_once_with(TARGET), .assert_not_called(), .assert_called_with(None), .assert_any_call(...) | тести з mock і spy |
| Кількість і порядок викликів | assert spy.record.call_count == 1 | журнал, навігатор |

### 3.2. Тестові двійники

Таблиця 3.2 — Використані тестові двійники

| Двійник | Вид | Що замінює і навіщо |
|---|---|---|
| FakeEventLog | Fake | Журнал моделі: робоча спрощена реалізація в пам'яті; тест перевіряє записані події |
| StubNavigator | Stub | Навігатор UAVS-18: повертає заздалегідь задані позиції та відстані, щоб відтворити маршрут TC-AG-07 без коду руху |
| Mock(spec=Navigator) | Mock | Навігатор: перевіряє, які виклики set_destination і move зробив модуль (перевірка поведінки) |
| Mock(wraps=FakeEventLog()) | Spy | Журнал: фіксує виклики record з аргументами й водночас передає їх справжньому фейку |

Stub і fake дають змогу перевіряти стан модуля після дії, mock і spy — взаємодію модуля із залежностями. Параметр spec у Mock гарантує, що тест не викличе метод, якого немає в інтерфейсі Navigator.

### 3.3. Лістинги тестів

Лістинг 2 — Тестові двійники (tests/doubles.py)

```
"""Test doubles for the dependencies of EnergyManager.
 
FakeEventLog  — fake: a working in-memory journal, simpler than the model's real one.
StubNavigator — stub: returns canned positions and distances instead of moving an agent.
Mocks and spies are made in the tests with unittest.mock.
"""
from uav_swarm.energy import Point
 
 
class FakeEventLog:
    def __init__(self) -> None:
        self.entries: list[tuple[str, dict]] = []
 
    def record(self, event: str, **data: object) -> None:
        self.entries.append((event, data))
 
    @property
    def events(self) -> list[str]:
        return [name for name, _ in self.entries]
 
 
class StubNavigator:
    """Replays a scripted route: each move() returns the next (position, distance) pair."""
 
    def __init__(self, start: Point, route: list[tuple[Point, float]] = ()) -> None:
        self.position = start
        self.route = list(route)
        self.destination: Point | None = None
        self.moves = 0
 
    def set_destination(self, point: Point | None) -> None:
        self.destination = point
 
    def move(self) -> float:
        self.moves += 1
        self.position, distance = self.route.pop(0)
        return distance
```

Лістинг 3 — Тести Battery та EnergyConfig (tests/test_battery.py)

```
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
```

Лістинг 4 — Тести EnergyManager (tests/test_energy_manager.py)

```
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
```

## 4. Результати виконання та покриття коду

Тести запущено командою «python -m pytest --cov --cov-report=term-missing --cov-report=html». Усі 30 тестів пройдено.

Лістинг 5 — Результат запуску тестів і звіт покриття

```
============================= test session starts =============================
platform win32 -- Python 3.12.10, pytest-9.2.0, pluggy-1.7.0 -- QA\PR5\.venv\Scripts\python.exe
rootdir: QA\PR5
configfile: pyproject.toml
testpaths: tests
plugins: cov-7.1.0
collecting ... collected 30 items
 
tests/test_battery.py::test_new_battery_is_full PASSED                   [  3%]
tests/test_battery.py::test_consumption_is_proportional_to_distance[0-100.0] PASSED [  6%]
tests/test_battery.py::test_consumption_is_proportional_to_distance[10-95.0] PASSED [ 10%]
tests/test_battery.py::test_consumption_is_proportional_to_distance[20-90.0] PASSED [ 13%]
tests/test_battery.py::test_consumption_is_proportional_to_distance[50-75.0] PASSED [ 16%]
tests/test_battery.py::test_level_never_drops_below_zero PASSED          [ 20%]
tests/test_battery.py::test_charge_is_capped_at_capacity PASSED          [ 23%]
tests/test_battery.py::test_level_outside_range_is_rejected[-5] PASSED   [ 26%]
tests/test_battery.py::test_level_outside_range_is_rejected[120] PASSED  [ 30%]
tests/test_battery.py::test_boundary_levels_are_accepted[0] PASSED       [ 33%]
tests/test_battery.py::test_boundary_levels_are_accepted[100] PASSED     [ 36%]
tests/test_battery.py::test_negative_distance_is_rejected PASSED         [ 40%]
tests/test_battery.py::test_default_config_matches_agreed_values PASSED  [ 43%]
tests/test_battery.py::test_invalid_config_is_rejected[kwargs0-capacity must be positive] PASSED [ 46%]
tests/test_battery.py::test_invalid_config_is_rejected[kwargs1-consumption_per_unit must be non-negative] PASSED [ 50%]
tests/test_battery.py::test_invalid_config_is_rejected[kwargs2-return_threshold must be within] PASSED [ 53%]
tests/test_battery.py::test_invalid_config_is_rejected[kwargs3-charge_rate must be positive] PASSED [ 56%]
tests/test_battery.py::test_config_is_immutable PASSED                   [ 60%]
tests/test_energy_manager.py::test_assigning_a_target_starts_the_flight PASSED [ 63%]
tests/test_energy_manager.py::test_idle_agent_neither_moves_nor_consumes PASSED [ 66%]
tests/test_energy_manager.py::test_return_threshold_boundary[21.0-State.FLYING] PASSED [ 70%]
tests/test_energy_manager.py::test_return_threshold_boundary[20.0-State.FLYING] PASSED [ 73%]
tests/test_energy_manager.py::test_return_threshold_boundary[19.999-State.RETURNING] PASSED [ 76%]
tests/test_energy_manager.py::test_return_threshold_boundary[19.0-State.RETURNING] PASSED [ 80%]
tests/test_energy_manager.py::test_low_battery_is_logged_through_spy PASSED [ 83%]
tests/test_energy_manager.py::test_return_charge_and_resume_cycle PASSED [ 86%]
tests/test_energy_manager.py::test_new_target_while_returning_does_not_cancel_the_return PASSED [ 90%]
tests/test_energy_manager.py::test_reaching_the_target_makes_the_agent_idle PASSED [ 93%]
tests/test_energy_manager.py::test_depleted_battery_stops_the_agent PASSED [ 96%]
tests/test_energy_manager.py::test_charging_without_a_mission_ends_idle PASSED [100%]
 
=============================== tests coverage ================================
______________ coverage: platform win32, python 3.12.10-final-0 _______________
 
Name                    Stmts   Miss Branch BrPart  Cover   Missing
-------------------------------------------------------------------
uav_swarm\__init__.py       0      0      0      0   100%
uav_swarm\energy.py        95      0     30      0   100%
-------------------------------------------------------------------
TOTAL                      95      0     30      0   100%
Coverage HTML written to dir htmlcov
============================= 30 passed in 0.18s ==============================
```

Таблиця 4.1 — Тестове покриття модуля uav_swarm/energy.py

| Показник | Значення |
|---|---|
| Тестів виконано / пройдено | 30 / 30 |
| Операторів у модулі / виконано | 95 / 95 |
| Гілок / покрито | 30 / 30, частково покритих — 0 |
| Покриття операторів | 100 % |
| Покриття гілок | 100 % |
| Виключено з підрахунку | 14 рядків інтерфейсів Protocol |

![](screenshots/coverage-index.png)

Рисунок 1 — HTML-звіт coverage.py: зведене покриття

![](screenshots/coverage-energy-top.png)

Рисунок 2 — HTML-звіт coverage.py для energy.py: виконані рядки позначено зеленим

## Висновки

Для модуля керування енергією агента БПЛА розроблено 30 модульних тестів на pytest. У тестах використано дев'ять типів перевірок: рівність, тотожність, наближене порівняння, очікуваний виняток, належність, тип об'єкта, умову над колекцією та перевірки викликів mock. Залежності модуля замінено чотирма тестовими двійниками — fake, stub, mock і spy, — тому модуль протестовано до того, як реалізовано код руху агента.

Покриття, виміряне pytest-cov, становить 100 % операторів і 100 % гілок. Високе покриття не гарантує відсутності дефектів, але показує, що кожна гілка логіки станів виконалась хоча б в одному тесті з перевіреним результатом.

## Додаток А. Код модуля uav_swarm/energy.py

Лістинг 6 — Модуль керування енергією агента (uav_swarm/energy.py)

```
"""Energy management of a UAV agent — story UAVS-19.
 
Parameter values close the requirement defects BR-AG-01 and UAVS-44 found in ПР4:
consumption 0.5 % per unit of distance, return to base when the level is *below*
20 %, charging 10 % per step up to 100 %. The level is checked at the start of a step.
 
Movement itself belongs to story UAVS-18, so the manager talks to it only through
the `Navigator` protocol; the model's journal is reached through `EventLog`.
"""
from __future__ import annotations
 
import math
from dataclasses import dataclass
from enum import Enum
from typing import Protocol
 
Point = tuple[float, float]
TOLERANCE = 1e-6
 
 
class State(Enum):
    IDLE = "IDLE"
    FLYING = "FLYING"
    RETURNING = "RETURNING"
    CHARGING = "CHARGING"
 
 
@dataclass(frozen=True)
class EnergyConfig:
    consumption_per_unit: float = 0.5
    return_threshold: float = 20.0
    charge_rate: float = 10.0
    capacity: float = 100.0
 
    def __post_init__(self) -> None:
        if self.capacity <= 0:
            raise ValueError(f"capacity must be positive, got {self.capacity}")
        if self.consumption_per_unit < 0:
            raise ValueError(f"consumption_per_unit must be non-negative, got {self.consumption_per_unit}")
        if not 0 <= self.return_threshold <= self.capacity:
            raise ValueError(f"return_threshold must be within 0..{self.capacity}, got {self.return_threshold}")
        if self.charge_rate <= 0:
            raise ValueError(f"charge_rate must be positive, got {self.charge_rate}")
 
 
class Battery:
    def __init__(self, level: float = 100.0, capacity: float = 100.0) -> None:
        if not 0 <= level <= capacity:
            raise ValueError(f"level must be within 0..{capacity}, got {level}")
        self.capacity = capacity
        self.level = float(level)
 
    def consume(self, distance: float, per_unit: float) -> float:
        if distance < 0:
            raise ValueError(f"distance must be non-negative, got {distance}")
        self.level = max(0.0, self.level - distance * per_unit)
        return self.level
 
    def charge(self, amount: float) -> float:
        self.level = min(self.capacity, self.level + amount)
        return self.level
 
    @property
    def is_full(self) -> bool:
        return self.level >= self.capacity - TOLERANCE
 
    @property
    def is_empty(self) -> bool:
        return self.level <= TOLERANCE
 
 
class Navigator(Protocol):
    """Movement of the agent (story UAVS-18)."""
 
    @property
    def position(self) -> Point: ...
 
    def set_destination(self, point: Point | None) -> None: ...
 
    def move(self) -> float:
        """Moves one step towards the destination and returns the distance travelled."""
 
 
class EventLog(Protocol):
    def record(self, event: str, **data: object) -> None: ...
 
 
class EnergyManager:
    def __init__(self, agent_id: int, battery: Battery, navigator: Navigator, log: EventLog,
                 base: Point, config: EnergyConfig | None = None) -> None:
        self.agent_id = agent_id
        self.battery = battery
        self.navigator = navigator
        self.log = log
        self.base = base
        self.config = config or EnergyConfig()
        self.state = State.IDLE
        self.mission_target: Point | None = None
 
    def assign_target(self, target: Point) -> None:
        self.mission_target = target
        if self.state in (State.IDLE, State.FLYING):
            self.state = State.FLYING
            self.navigator.set_destination(target)
 
    def step(self, step_no: int) -> None:
        if self.state is State.FLYING and self.battery.level < self.config.return_threshold:
            self.state = State.RETURNING
            self.navigator.set_destination(self.base)
            self.log.record("low_battery", agent=self.agent_id, step=step_no, level=self.battery.level)
 
        if self.state is State.CHARGING:
            self._charge(step_no)
        elif self.state in (State.FLYING, State.RETURNING):
            self._fly(step_no)
 
    def _charge(self, step_no: int) -> None:
        self.battery.charge(self.config.charge_rate)
        if not self.battery.is_full:
            return
        self.log.record("charged", agent=self.agent_id, step=step_no)
        if self.mission_target is None:
            self.state = State.IDLE
        else:
            self.state = State.FLYING
            self.navigator.set_destination(self.mission_target)
 
    def _fly(self, step_no: int) -> None:
        self.battery.consume(self.navigator.move(), self.config.consumption_per_unit)
        if self.state is State.RETURNING and self._at(self.base):
            self.state = State.CHARGING
            self.log.record("arrived_at_base", agent=self.agent_id, step=step_no)
        elif self.state is State.FLYING and self._at(self.mission_target):
            self.state = State.IDLE
            self.mission_target = None
            self.log.record("target_reached", agent=self.agent_id, step=step_no)
        elif self.battery.is_empty:
            self.state = State.IDLE
            self.navigator.set_destination(None)
            self.log.record("battery_depleted", agent=self.agent_id, step=step_no)
 
    def _at(self, point: Point | None) -> bool:
        return point is not None and math.dist(self.navigator.position, point) <= TOLERANCE
```

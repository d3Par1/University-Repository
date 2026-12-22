# ПР7. Тестування Web UI з використанням Selenium / Playwright

## 1. Вебдодаток, що тестується

Командний проєкт «Мультиагентна програмна система моделювання та координації групи БПЛА на основі Mesa» має вебінтерфейс: історія UAVS-27, яку розробляю я, вимагає показувати симуляцію в браузері. Тому для тестування обрано власний вебдодаток проєкту, окреме погодження не потрібне.

Таблиця 1.1 — Критерії приймання історії UAVS-27

| Критерій приймання UAVS-27 | Як реалізовано |
|---|---|
| SolaraViz відображає всі типи об'єктів різними маркерами | SVG-карта: дрони — кола з кольором за станом, цілі — порожні або зелені кола, база — синій квадрат, перешкоди — сірі багатокутники, заборонена зона — червона штрихова |
| Кнопки старт / пауза / крок | Кнопки RESET, ▶ / ❚❚ і STEP панелі Controls SolaraViz |

Додаток написано на Python: модель — Mesa 3.5, вебсервер і інтерфейс — Solara. Карта та панель стану місії — власні компоненти, які малюють кожен об'єкт окремим елементом SVG або HTML з атрибутами id, class і data-*. Завдяки цьому тест може знайти будь-який дрон чи ціль локатором і перевірити його стан (рисунок 1).

![](screenshots/01-app-map.png)

Рисунок 1 — Вебдодаток: карта місії після 24 кроків, seed 7

Таблиця 1.2 — Склад вебдодатку

| Модуль | Призначення |
|---|---|
| uav_swarm/app.py | Сторінка Solara: карта, легенда, панель стану (UAVS-27) |
| uav_swarm/model.py | Модель Mesa: дрони, цілі, журнал подій, крок симуляції |
| uav_swarm/environment.py | Карта з перешкодами й забороненими зонами (UAVS-16) |
| uav_swarm/energy.py | Витрата заряду, повернення на базу, зарядка (UAVS-19, ПР5) |
| uav_swarm/stand_ins.py | Тимчасові спрощення історій напарника UAVS-18, 20, 22: прямий політ, виявлення за відстанню, найближча вільна ціль |

Сервер запускається командою «solara run uav_swarm.app --port 8765» і відкривається за адресою http://127.0.0.1:8765.

## 2. Інструменти

Таблиця 2.1 — Інструменти тестування

| Інструмент | Версія | Призначення |
|---|---|---|
| Playwright for Python | 1.65.2 | Керування браузером: Playwright API і запис сценаріїв (Codegen) |
| Chromium (Chrome for Testing) | 159.0 | Браузер, у якому виконуються тести |
| pytest | 9.2.0 | Запуск тестів, фікстури |
| pytest-playwright | 0.10.0 | Фікстури browser і page, параметр --browser |
| Mesa / Solara | 3.5.3 / 1.66.3 | Модель і вебінтерфейс додатку, що тестується |
| Python | 3.12.10 | Мова додатку й тестів |

Завдання дозволяє замість Selenium використати Playwright. Обрано Playwright: його макро-рекордер Codegen входить до бібліотеки й записує дії одразу як код на Python, а перевірки expect самі чекають на потрібний стан сторінки. Для Solara це важливо: сторінка оновлюється через WebSocket, і після кліку новий стан з'являється не миттєво.

## 3. Запис сценарію в режимі макро-рекордера

Сценарій записано в Playwright Codegen — аналогу Selenium IDE. Рекордер запущено командою «playwright codegen --target python-pytest -o recorded/test_recorded.py http://127.0.0.1:8765»: він відкриває браузер із панеллю запису та вікно Playwright Inspector, у якому код з'являється під час дій користувача (рисунок 2). Записано 11 дій з елементами керування симуляцією (таблиця 3.1).

![](images/01.png)

Рисунок 2 — Запис сценарію: браузер із панеллю Codegen

Таблиця 3.1 — Дії записаного сценарію

| № | Дія користувача | Мета |
|---|---|---|
| 1 | Клік STEP | Модель робить один крок |
| 2 | Клік STEP | Ще один крок |
| 3 | Клік ▶ | Запуск симуляції |
| 4 | Клік RESET | Зупинка й перезапуск моделі |
| 5–7 | Три кліки STEP | Покроковий перегляд після перезапуску |
| 8 | Клік ▶ | Повторний запуск |
| 9 | Прапорець Use Threads | Обчислення моделі в окремому потоці |
| 10 | Клік RESET | Перезапуск моделі |
| 11 | Клік ▶ | Запуск з початку |

Codegen зберіг сценарій у файлі recorded/test_recorded.py (лістинг 1) — він виконує ту саму роль, що side-файл Selenium IDE. У записі 11 рядків дій. Рекордер сам обрав локатори за роллю та назвою елемента — get_by_role("button", name="Step"), а не за CSS-класами, які змінюються разом із версткою.

Лістинг 1 — Записаний сценарій (recorded/test_recorded.py)

```
import pytest
import re
from playwright.sync_api import Page, expect
 
 
@pytest.fixture(scope="session")
def browser_context_args(browser_context_args, playwright):
    return {"viewport": {"width":1500,"height":950}}
 
 
def test_example(page: Page) -> None:
    page.goto("http://127.0.0.1:8765/")
    page.get_by_role("button", name="Step").click()
    page.get_by_role("button", name="Step").click()
    page.get_by_role("button", name="▶").click()
    page.get_by_role("button", name="Reset").click()
    page.get_by_role("button", name="Step").click()
    page.get_by_role("button", name="Step").click()
    page.get_by_role("button", name="Step").click()
    page.get_by_role("button", name="▶").click()
    page.get_by_role("checkbox", name="Use Threads").check()
    page.get_by_role("button", name="Reset").click()
    page.get_by_role("button", name="▶").click()
```

Записаний сценарій відтворюється командою «pytest recorded/test_recorded.py» і проходить. Проте він лише повторює дії й не містить жодної перевірки: тест пройде, навіть якщо модель не зробить жодного кроку. Тому на основі тих самих дій написано три тести з явними перевірками й очікуваннями (розділ 4).

## 4. Автоматизовані тести на Playwright API

Тести написано на Python із Playwright API та pytest-playwright і виконано в Chromium. Фікстура app_url (лістинг 2) один раз на сесію запускає сервер додатку на вільному порту і чекає, доки він відповість. Кожен тест отримує нову сторінку, тобто новий сеанс Solara з власною моделлю, тому тести не залежать один від одного.

Таблиця 4.1 — Тести вебінтерфейсу

| Тест | Що перевіряє | Дії |
|---|---|---|
| test_map_shows_every_object_type_with_its_own_marker | Критерій 1 UAVS-27: на карті 4 дрони, 6 цілей, 2 перешкоди, заборонена зона й база; типи об'єктів відрізняються формою або кольором | Відкрити сторінку |
| test_step_button_advances_the_model_by_one_step | Критерій 2: кожен клік STEP збільшує лічильник на 1; дрон D1 переміщується і витрачає заряд | 3 кліки STEP |
| test_play_pause_and_reset_with_another_seed | Критерій 2: ▶ запускає модель, ❚❚ зупиняє, RESET перезапускає її з новим seed | ▶, ❚❚, введення seed 42, RESET |

### 4.1. Локатори

Таблиця 4.2 — Використані локатори

| Тип локатора | Приклад | Що знаходить |
|---|---|---|
| XPath | //*[local-name()='circle'][contains(@class, 'target')] | Цілі на SVG-карті |
| XPath | //table[@id='drone-table']//tr[@data-drone='D1']/td[@class='battery'] | Заряд дрона D1 у таблиці |
| CSS | [data-testid=mission-map] g.drone | Дрони на карті |
| id | #base | База зарядки |
| Роль і назва | get_by_role("button", name="Step") | Кнопку STEP |
| Підпис поля | get_by_label("Seed") | Поле Seed |
| Текст | get_by_text("Time: 3.0") | Лічильник часу Mesa |
| data-testid | get_by_test_id("step") | Лічильник кроків панелі |

Елементи SVG належать до іншого простору імен, ніж HTML, тому XPath-вираз //circle їх не знаходить. У тестах використано local-name(), що порівнює лише ім'я тегу.

### 4.2. Перевірки та очікування

Таблиця 4.3 — Перевірки та очікування в тестах

| Перевірка або очікування | Приклад |
|---|---|
| Кількість елементів | expect(drones).to_have_count(4) |
| Видимість | expect(page.locator("#base")).to_be_visible() |
| Значення атрибута | to_have_attribute("data-state", "FLYING") |
| Обчислений стиль | to_have_css("fill", "rgb(73, 80, 87)") |
| Точний текст / список текстів | to_have_text("0"), to_have_text(SEED_42_BATTERY) |
| Стан кнопки | to_be_disabled(), to_be_enabled() |
| Звичайний assert | assert battery(page, "D1") < start_battery |
| Явне очікування елемента | page.wait_for_selector("#mission-map", state="visible") |
| Очікування з тайм-аутом | expect(counter).to_have_text(expected, timeout=5_000) |
| Очікування умови | page.wait_for_function("() => Number(...) >= 5") |
| Фіксована пауза | page.wait_for_timeout(1_000) |

Перевірки expect повторюються, доки умова не виконається або не мине тайм-аут, тобто самі є очікуваннями. Фіксована пауза використана один раз — щоб переконатися, що після натискання ❚❚ лічильник кроків більше не змінюється.

Лістинг 2 — Запуск сервера додатку та відкриття сторінки (tests/conftest.py)

```
"""Starts the web application (Solara server) once per test session.
 
The browser and the page come from pytest-playwright: every test gets a fresh page, so a new
Solara session with its own model. map_page waits until the map has been drawn.
"""
import os
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path
 
import pytest
 
ROOT = Path(__file__).parent.parent
 
 
def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]
 
 
@pytest.fixture(scope="session")
def app_url():
    port = free_port()
    server = subprocess.Popen(
        [sys.executable, "-m", "solara", "run", "uav_swarm.app", "--host", "127.0.0.1",
         "--port", str(port), "--no-open", "--production"],
        cwd=ROOT, env={**os.environ, "PYTHONPATH": str(ROOT)},
        stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
    url = f"http://127.0.0.1:{port}/"
    deadline = time.monotonic() + 60
    while True:
        try:
            urllib.request.urlopen(url, timeout=2)
            break
        except OSError:
            if server.poll() is not None or time.monotonic() > deadline:
                server.kill()
                raise RuntimeError("the Solara server did not start")
            time.sleep(0.5)
    yield url
    server.terminate()
    server.wait(timeout=10)
 
 
@pytest.fixture
def map_page(page, app_url):
    page.goto(app_url)
    page.wait_for_selector("#mission-map", state="visible", timeout=30_000)   # explicit wait
    return page
```

Лістинг 3 — Тести вебінтерфейсу (tests/test_mission_map.py)

```
"""UI tests of the mission map (story UAVS-27) with the Playwright API, browser Chromium.
 
Acceptance criteria of UAVS-27:
  1. The map shows every type of object with its own marker.
  2. Start / pause / step buttons control the simulation.
Locators used: CSS, XPath, id, role, label, text and data-testid.
"""
import re
 
from playwright.sync_api import Page, expect
 
DRONE_ROW = "//table[@id='drone-table']//tr[@data-drone='{}']/td[@class='{}']"
SEED_42_BATTERY = ["45.6", "75.8", "56.6", "62.9"]       # initial charge of D1..D4, seed 42
 
 
def battery(page: Page, drone: str) -> float:
    return float(page.locator(f"xpath={DRONE_ROW.format(drone, 'battery')}").inner_text())
 
 
def test_map_shows_every_object_type_with_its_own_marker(map_page: Page):
    page = map_page
    the_map = page.get_by_role("img", name="Карта місії")                   # role locator
    expect(the_map).to_be_visible()
 
    drones = page.locator("[data-testid=mission-map] g.drone")              # CSS
    targets = page.locator("xpath=//*[local-name()='circle'][contains(@class, 'target')]")
    obstacles = page.locator("xpath=//*[local-name()='polygon'][@class='obstacle']")
    expect(drones).to_have_count(4)
    expect(targets).to_have_count(6)
    expect(obstacles).to_have_count(2)
    expect(page.locator(".no-fly-zone")).to_have_count(1)
    expect(page.locator("#base")).to_be_visible()                           # id
 
    # every object of a type has the marker of its type, and no two types share a marker
    look = "es => es.map(e => [e.tagName, getComputedStyle(e).fill, getComputedStyle(e).stroke].join())"
    markers = {}
    for name, objects, count in [("drone", drones.locator(".drone-body"), 4), ("target", targets, 6),
                                 ("obstacle", obstacles, 2), ("no-fly", page.locator(".no-fly-zone"), 1),
                                 ("base", page.locator("#base"), 1)]:
        looks = objects.evaluate_all(look)
        assert len(looks) == count
        assert len(set(looks)) == 1, f"{name}: objects of one type look different: {looks}"
        markers[name] = looks[0]
    assert len(set(markers.values())) == len(markers), markers
 
    for drone in drones.all():                                              # each drone is IDLE
        expect(drone).to_have_attribute("data-state", "IDLE")
        expect(drone.locator(".drone-body")).to_have_css("fill", "rgb(73, 80, 87)")
    for target in targets.all():                                            # no target is found yet
        expect(target).to_have_attribute("data-found", "false")
        expect(target).to_have_css("stroke", "rgb(221, 34, 34)")
    for obstacle in obstacles.all():
        expect(obstacle).to_have_css("fill", "rgb(154, 163, 173)")
    expect(page.get_by_text(re.compile(r"Знайдено цілей: 0 з 6"))).to_be_visible()      # text
    expect(page.locator("#legend li")).to_have_count(5)
 
 
def test_step_button_advances_the_model_by_one_step(map_page: Page):
    page = map_page
    step_button = page.get_by_role("button", name="Step")
    counter = page.get_by_test_id("step")                                   # data-testid
    d1_body = page.locator("g.drone[data-id='D1'] .drone-body")
    start_x, start_battery = d1_body.get_attribute("cx"), battery(page, "D1")
    expect(counter).to_have_text("0")
 
    for expected in ("1", "2", "3"):
        step_button.click()
        expect(counter).to_have_text(expected, timeout=5_000)              # waits for the server
 
    expect(page.locator(f"xpath={DRONE_ROW.format('D1', 'state')}")).to_have_text("політ")
    expect(page.locator("g.drone[data-id='D1']")).to_have_attribute("data-state", "FLYING")
    assert d1_body.get_attribute("cx") != start_x                           # D1 has moved
    assert battery(page, "D1") < start_battery                              # and spent charge
    expect(page.get_by_text("Time: 3.0")).to_be_visible()                  # Mesa's own counter
 
 
def test_play_pause_and_reset_with_another_seed(map_page: Page):
    page = map_page
    play = page.get_by_role("button", name="▶")
    step_button = page.get_by_role("button", name="Step")
    counter = page.get_by_test_id("step")
 
    play.click()
    page.wait_for_function(                                                 # wait for a condition
        "() => Number(document.querySelector('[data-testid=step]').textContent) >= 5",
        timeout=15_000)
    expect(step_button).to_be_disabled()                                    # no manual steps
    page.get_by_role("button", name="❚❚").click()
    expect(step_button).to_be_enabled()
    page.wait_for_timeout(500)          # a step already started before the pause may still finish
    paused_at = counter.inner_text()
    page.wait_for_timeout(1_000)                                            # fixed pause
    assert counter.inner_text() == paused_at                                # model has stopped
 
    seed = page.get_by_label("Seed")                                        # label locator
    seed.fill("42")
    seed.press("Enter")
    page.get_by_role("button", name="Reset").click()
    expect(counter).to_have_text("0")
    expect(page.get_by_test_id("found")).to_have_text("0")
    expect(page.locator("#drone-table td.battery")).to_have_text(SEED_42_BATTERY)
    expect(page.locator("#mission-status")).to_have_text("Місія триває")
```

## 5. Результати виконання

Тести запущено командою «python -m pytest» з каталогу роботи; параметр --browser chromium задано в pyproject.toml. Усі 3 тести пройдено (лістинг 4). Щоб перевірити стабільність, набір запускався тричі поспіль, і кожен запуск був успішним.

Лістинг 4 — Результат запуску тестів

```
============================= test session starts =============================
platform win32 -- Python 3.12.10, pytest-9.2.0, pluggy-1.7.0
cachedir: .pytest_cache
rootdir: University-Repository\Year-3\Semester-1\SoftwareEngineering\QA\PR7
configfile: pyproject.toml
testpaths: tests
plugins: anyio-4.16.0, platformdirs-4.14.8, playwright-0.10.0
collecting ... collected 3 items
 
tests/test_mission_map.py::test_map_shows_every_object_type_with_its_own_marker[chromium] PASSED [ 33%]
tests/test_mission_map.py::test_step_button_advances_the_model_by_one_step[chromium] PASSED [ 66%]
tests/test_mission_map.py::test_play_pause_and_reset_with_another_seed[chromium] PASSED [100%]
 
============================= 3 passed in 15.29s ==============================
```

### 5.1. Що виявило тестування

Під час розробки тесту на паузу перевірка «після ❚❚ лічильник не змінюється» один раз не пройшла: лічильник змінився з 5 на 6. Причина — у циклі відтворення SolaraViz: він спочатку чекає інтервал, а потім робить крок, тому пауза, натиснута під час очікування, пропускає ще один крок. Це поведінка бібліотеки Mesa, а не додатку, тому тест спершу чекає завершення такого кроку, а потім перевіряє, що модель зупинилась.

Також із seed 42 усі чотири дрони розряджаються далеко від бази: поріг повернення 20 % не враховує відстань до бази. Це обмеження вимоги UAVS-19, яке варто обговорити з командою, а не дефект вебінтерфейсу.

### 5.2. Зміни після перевірки

Зауваження викладача (09.12.2026): недостатньо перевіряти форму та колір перших дронів, цілей і перешкод у колекціях. Тест test_map_shows_every_object_type_with_its_own_marker змінено: тепер він зчитує тег, заливку й контур кожного елемента колекції, перевіряє, що всі об'єкти одного типу мають однаковий маркер, а маркери різних типів відрізняються. Стан і колір кожного дрона, цілі та перешкоди перевіряються окремо в циклі.

Щоб переконатися, що перевірка діє, у додатку по черзі змінено колір лише третього дрона і лише останньої цілі. Обидві зміни тест виявив; попередня версія, яка дивилась тільки на перший елемент, їх пропустила б.

## Висновки

Для вебінтерфейсу командного проєкту — карти місії рою БПЛА (історія UAVS-27) — виконано тестування з Playwright. У рекордері Codegen записано сценарій з 11 дій, він відтворюється автоматично. На Playwright API написано три тести, які перевіряють обидва критерії приймання історії; усі 3 тести проходять у Chromium.

У тестах використано сім типів локаторів, зокрема XPath для елементів SVG і таблиці, перевірки кількості, видимості, атрибутів, стилю, тексту й стану кнопок, а також явні очікування елемента та умови і автоматичні очікування expect. Тест паузи виявив, що після натискання ❚❚ модель може зробити ще один крок.

## Додаток А. Код вебдодатку

Лістинг 5 — Сторінка з картою місії (uav_swarm/app.py)

```
"""Browser map of the swarm — story UAVS-27. Run: solara run uav_swarm/app.py
 
SolaraViz provides the Reset / play-pause / Step buttons; the map and the mission panel are
custom components that draw every object as its own SVG or HTML element.
"""
from html import escape
 
import solara
from mesa.visualization import SolaraViz
from mesa.visualization.utils import update_counter
 
from uav_swarm.model import SENSOR_RANGE, SwarmModel
 
STATE_UA = {"IDLE": "очікування", "FLYING": "політ", "RETURNING": "повернення",
            "CHARGING": "зарядка"}
 
 
def _points(polygon, h):
    return " ".join(f"{x},{h - y}" for x, y in polygon.vertices)
 
 
def map_svg(model: SwarmModel) -> str:
    a, h = model.area, model.area.height
    parts = [f'<svg id="mission-map" data-testid="mission-map" viewBox="0 0 {a.width} {h}" '
             f'width="340" height="340" role="img" aria-label="Карта місії">',
             f'<rect class="area" x="0" y="0" width="{a.width}" height="{h}"/>']
    parts += [f'<polygon class="obstacle" points="{_points(p, h)}"/>' for p in a.obstacles]
    parts += [f'<polygon class="no-fly-zone" points="{_points(p, h)}"/>' for p in a.no_fly_zones]
    bx, by = model.base
    parts.append(f'<rect id="base" class="base" x="{bx - 2.5}" y="{h - by - 2.5}" width="5" '
                 f'height="5"><title>База зарядки</title></rect>')
    for t in model.targets:
        x, y = t.pos
        parts.append(f'<circle class="target{" found" if t.found else ""}" data-id="{t.name}" '
                     f'data-found="{str(t.found).lower()}" cx="{x}" cy="{h - y}" r="2">'
                     f'<title>Ціль {t.name}</title></circle>')
    for d in model.drones:
        x, y = d.position
        state = d.energy.state.value
        parts.append(f'<g class="drone" data-id="D{d.number}" data-state="{state}">'
                     f'<circle class="sensor" cx="{x:.2f}" cy="{h - y:.2f}" r="{SENSOR_RANGE}"/>'
                     f'<circle class="drone-body" cx="{x:.2f}" cy="{h - y:.2f}" r="1.6"/>'
                     f'<title>Дрон D{d.number}: {STATE_UA[state]}</title></g>')
    parts.append("</svg>")
    return "".join(parts)
 
 
def panel_html(model: SwarmModel) -> str:
    rows = "".join(
        f'<tr data-drone="D{d.number}"><td>D{d.number}</td>'
        f'<td class="state">{STATE_UA[d.energy.state.value]}</td>'
        f'<td class="battery">{d.energy.battery.level:.1f}</td></tr>' for d in model.drones)
    events = "".join(f"<li>Крок {data.get('step')}: {escape(name)} (D{data.get('agent')})</li>"
                     for name, data in model.log.entries[-4:])
    status = "Місію завершено" if not model.running else "Місія триває"
    return (f'<div id="mission-panel"><h3>Стан місії</h3>'
            f'<p id="step-counter">Крок: <span data-testid="step">{model.step_count}</span></p>'
            f'<p id="targets-found">Знайдено цілей: <span data-testid="found">{model.found}'
            f'</span> з <span data-testid="total">{len(model.targets)}</span></p>'
            f'<p id="mission-status">{status}</p>'
            f'<table id="drone-table"><thead><tr><th>Дрон</th><th>Стан</th><th>Заряд, %</th>'
            f'</tr></thead><tbody>{rows}</tbody></table>'
            f'<h4>Журнал подій</h4><ul id="event-log">{events}</ul></div>')
 
 
LEGEND = ('<ul id="legend">'
          '<li class="legend-drone">Дрон: синій — політ, помаранчевий — повернення, '
          'зелений — зарядка, сірий — очікування</li>'
          '<li class="legend-target">Ціль: біла — не знайдена, зелена — знайдена</li>'
          '<li class="legend-base">Синій квадрат — база зарядки</li>'
          '<li class="legend-obstacle">Сірий багатокутник — перешкода</li>'
          '<li class="legend-no-fly">Червона штрихова зона — заборонена для польоту</li></ul>')
 
CSS = """
#mission-map .area { fill: #f7f9fc; stroke: #8899aa; stroke-width: .3 }
#mission-map .obstacle { fill: #9aa3ad }
#mission-map .no-fly-zone { fill: rgba(220, 40, 40, .18); stroke: #d22;
                            stroke-dasharray: 1 1; stroke-width: .4 }
#mission-map .base { fill: #2b6cb0 }
#mission-map .target { fill: #fff; stroke: #d22; stroke-width: .6 }
#mission-map .target.found { fill: #2f9e44; stroke: #2f9e44 }
#mission-map .sensor { fill: none; stroke: #999; stroke-width: .2; stroke-dasharray: .8 .8 }
#mission-map .drone[data-state=FLYING] .drone-body { fill: #1c7ed6 }
#mission-map .drone[data-state=RETURNING] .drone-body { fill: #f08c00 }
#mission-map .drone[data-state=CHARGING] .drone-body { fill: #2f9e44 }
#mission-map .drone[data-state=IDLE] .drone-body { fill: #495057 }
.map-row { display: flex; gap: 10px; align-items: flex-start }
#legend { font-size: 12px; margin: 0; padding-left: 16px; line-height: 1.3; max-width: 160px }
#drone-table { border-collapse: collapse }
#drone-table td, #drone-table th { border: 1px solid #ccc; padding: 2px 8px }
"""
 
 
@solara.component
def MissionMap(model):
    update_counter.get()
    solara.Style(CSS)
    solara.HTML(tag="div", unsafe_innerHTML=f'<div class="map-row">{map_svg(model)}{LEGEND}</div>')
 
 
@solara.component
def MissionPanel(model):
    update_counter.get()
    solara.HTML(tag="div", unsafe_innerHTML=panel_html(model))
 
 
@solara.component
def Page():
    model = solara.use_memo(SwarmModel, [])     # every browser session gets its own model
    SolaraViz(model, components=[MissionMap, MissionPanel], name="UAV Swarm Mesa — карта місії",
              model_params={"seed": {"type": "InputText", "value": 7, "label": "Seed"},
                            "n_drones": 4},
              play_interval=150)
```

Лістинг 6 — Модель місії (uav_swarm/model.py)

```
"""Mesa model of a search mission that the browser map (UAVS-27) displays."""
from __future__ import annotations
 
import math
 
import mesa
 
from uav_swarm.energy import Battery, EnergyManager, State
from uav_swarm.environment import FlightArea
from uav_swarm.stand_ins import StraightLineNavigator, nearest_free_target
 
MISSION = {
    "width": 100, "height": 100, "base": (5, 5),
    "obstacles": [[(30, 30), (45, 30), (45, 45), (30, 45)],
                  [(60, 65), (75, 60), (80, 75), (65, 82)]],
    "no_fly_zones": [[(55, 15), (75, 15), (75, 30), (55, 30)]],
    "targets": [(20, 70), (50, 52), (88, 40), (90, 90), (15, 35), (70, 8)],
}
SENSOR_RANGE = 5.0
 
 
class EventLog:
    """Journal of the model; EnergyManager writes to it through EventLog.record()."""
 
    def __init__(self) -> None:
        self.entries: list[tuple[str, dict]] = []
 
    def record(self, event: str, **data: object) -> None:
        self.entries.append((event, data))
 
 
class Target(mesa.Agent):
    def __init__(self, model: SwarmModel, name: str, pos: tuple[float, float]) -> None:
        super().__init__(model)
        self.name, self.pos = name, pos
        self.found = False
        self.assigned_to: Drone | None = None
 
 
class Drone(mesa.Agent):
    def __init__(self, model: SwarmModel, number: int, start, level: float) -> None:
        super().__init__(model)
        self.number = number
        self.navigator = StraightLineNavigator(start)
        self.energy = EnergyManager(number, Battery(level), self.navigator, model.log, model.base)
        self.target: Target | None = None
 
    @property
    def position(self):
        return self.navigator.position
 
    def step(self) -> None:
        if self.energy.state is State.IDLE and not self.energy.battery.is_empty:
            self.target = nearest_free_target(self.position, self.model.targets)
            if self.target is not None:
                self.target.assigned_to = self
                self.energy.assign_target(self.target.pos)
        self.energy.step(self.model.step_count)
        for target in self.model.targets:
            if not target.found and math.dist(self.position, target.pos) <= SENSOR_RANGE:
                target.found = True
                self.model.log.record("target_found", agent=self.number,
                                      step=self.model.step_count, target=target.name)
        if self.target is not None and self.target.found and self.energy.state is State.FLYING:
            self.target = None
            self.energy.state = State.IDLE
        elif self.target is not None and self.energy.state is not State.FLYING:
            self.target.assigned_to = None      # returning or out of charge: release the target
            self.target = None
 
 
class SwarmModel(mesa.Model):
    def __init__(self, n_drones: int = 4, seed: int = 7, mission: dict | None = None) -> None:
        super().__init__(rng=seed)
        mission = mission or MISSION
        self.seed = seed
        self.area = FlightArea.from_config(mission)
        self.base = tuple(mission["base"])
        self.log = EventLog()
        self.step_count = 0
        self.targets = [Target(self, f"T{i}", tuple(p))
                        for i, p in enumerate(mission["targets"], 1)]
        self.drones = []
        for n in range(1, n_drones + 1):
            start = (self.base[0] + self.random.uniform(0, 4),
                     self.base[1] + self.random.uniform(0, 4))
            level = round(self.random.uniform(25, 100), 1)
            self.drones.append(Drone(self, n, start, level))
 
    @property
    def found(self) -> int:
        return sum(t.found for t in self.targets)
 
    def step(self) -> None:
        self.step_count += 1
        for drone in self.drones:
            drone.step()
        self.running = self.found < len(self.targets)
```

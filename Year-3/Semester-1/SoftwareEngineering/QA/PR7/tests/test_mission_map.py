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

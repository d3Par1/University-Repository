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

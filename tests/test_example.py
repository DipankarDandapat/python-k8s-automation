import os
import sys
import time
from datetime import datetime


def log(msg):
    sys.stderr.write(f"[{datetime.now().strftime('%H:%M:%S')}] {msg}\n")
    sys.stderr.flush()


def test_github(driver):
    w = os.getenv("PYTEST_XDIST_WORKER", "main")
    log(f"[{w}] test_github START on {driver.name}")
    driver.get("https://github.com")
    time.sleep(30)
    log(f"[{w}] test_github title='{driver.title}'")
    assert "GitHub" in driver.title


def test_stackoverflow(driver):
    w = os.getenv("PYTEST_XDIST_WORKER", "main")
    log(f"[{w}] test_stackoverflow START on {driver.name}")
    driver.get("https://stackoverflow.com")
    time.sleep(30)
    log(f"[{w}] test_stackoverflow title='{driver.title}'")
    assert "Stack Overflow" in driver.title


def test_python_org(driver):
    w = os.getenv("PYTEST_XDIST_WORKER", "main")
    log(f"[{w}] test_python_org START on {driver.name}")
    driver.get("https://www.python.org")
    time.sleep(30)
    log(f"[{w}] test_python_org title='{driver.title}'")
    assert "Python" in driver.title


def test_mozilla(driver):
    w = os.getenv("PYTEST_XDIST_WORKER", "main")
    log(f"[{w}] test_mozilla START on {driver.name}")
    driver.get("https://www.mozilla.org")
    time.sleep(30)
    log(f"[{w}] test_mozilla title='{driver.title}'")
    assert "Mozilla" in driver.title


def test_reddit(driver):
    w = os.getenv("PYTEST_XDIST_WORKER", "main")
    log(f"[{w}] test_reddit START on {driver.name}")
    driver.get("https://www.reddit.com")
    time.sleep(30)
    log(f"[{w}] test_reddit title='{driver.title}'")
    assert "Reddit" in driver.title


def test_bbc(driver):
    w = os.getenv("PYTEST_XDIST_WORKER", "main")
    log(f"[{w}] test_bbc START on {driver.name}")
    driver.get("https://www.bbc.com")
    time.sleep(30)
    log(f"[{w}] test_bbc title='{driver.title}'")
    assert "BBC" in driver.title


def test_openai(driver):
    w = os.getenv("PYTEST_XDIST_WORKER", "main")
    log(f"[{w}] test_openai START on {driver.name}")
    driver.get("https://openai.com")
    time.sleep(30)
    log(f"[{w}] test_openai title='{driver.title}'")
    assert "OpenAI" in driver.title


def test_youtube(driver):
    w = os.getenv("PYTEST_XDIST_WORKER", "main")
    log(f"[{w}] test_youtube START on {driver.name}")
    driver.get("https://www.youtube.com")
    time.sleep(30)
    log(f"[{w}] test_youtube title='{driver.title}'")
    assert "YouTube" in driver.title

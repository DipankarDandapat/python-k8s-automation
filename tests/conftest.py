import pytest
import sys
import os
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.chrome.options import Options as ChromeOptions
from selenium.webdriver.firefox.options import Options as FirefoxOptions


def log(msg):
    """Write to stderr to bypass pytest-xdist output capture."""
    sys.stderr.write(f"[{datetime.now().strftime('%H:%M:%S')}] {msg}\n")
    sys.stderr.flush()


@pytest.fixture(params=["chrome", "firefox"], scope="function")
def driver(request):
    browser = request.param
    worker = os.getenv("PYTEST_XDIST_WORKER", "main")
    grid_url = os.getenv("SELENIUM_HUB_URL", "http://localhost:4444/wd/hub")

    log(f"[{worker}] Requesting {browser} session from hub...")

    if browser == "chrome":
        options = ChromeOptions()
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        d = webdriver.Remote(command_executor=grid_url, options=options)
    elif browser == "firefox":
        options = FirefoxOptions()
        d = webdriver.Remote(command_executor=grid_url, options=options)
    else:
        raise ValueError(f"Unsupported browser: {browser}")

    log(f"[{worker}] Got {browser} session: {d.session_id[:8]}")

    yield d

    log(f"[{worker}] Closing {browser} session")
    d.quit()


def pytest_runtest_logreport(report):
    """Hook that fires after each test phase - runs in main process."""
    if report.when == "call":
        worker = report.nodeid
        status = "PASSED" if report.passed else "FAILED"
        log(f"{status} | {worker} | duration={report.duration:.1f}s")

"""Run the local static demo at phone and desktop viewport sizes."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
import os
import shutil
from playwright.sync_api import sync_playwright


def exercise(page, width):
    errors = []
    page.on('pageerror', lambda err: errors.append(str(err)))
    page.set_default_timeout(8000)
    page.goto(f'http://127.0.0.1:{http.server_port}/', wait_until='networkidle')
    assert not errors, errors
    assert page.evaluate('document.documentElement.scrollWidth') <= width
    page.select_option('#model','baseline')
    assert page.is_hidden('#band')
    page.select_option('#day','2012-10-30')
    page.locator('#cap').press('End')
    assert '1000' in page.inner_text('#value')
    print(page.inner_text('#stats'))
    assert not errors, errors


if __name__ == '__main__':
    host = partial(SimpleHTTPRequestHandler, directory='web')
    with ThreadingHTTPServer(('127.0.0.1', 0), host) as http:
        Thread(target=http.serve_forever, daemon=True).start()
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(executable_path=os.getenv('CHROME_BIN') or shutil.which('google-chrome'))
                for width, height in [(390, 844), (1366, 900)]:
                    page = browser.new_page(viewport={'width': width, 'height': height})
                    exercise(page, width)
                    page.close()
                    print(f'Passed {width} × {height}')
                browser.close()
        finally:
            http.shutdown()

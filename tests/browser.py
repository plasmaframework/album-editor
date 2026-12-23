"""Exercise the real Sleeve binary on private, disposable SQLite files."""

import os
import re
import subprocess
import time
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]


@contextmanager
def server(db, root=ROOT):
    env = dict(os.environ, HOST='127.0.0.1', PORT='0', SLEEVE_DB=str(db), PATH='')
    log = db.with_suffix('.log')
    with (
        log.open('wb') as output,
        subprocess.Popen(
            [root / 'bin/app'], cwd=root, env=env, stdout=output, stderr=subprocess.STDOUT
        ) as process,
    ):
        try:
            deadline = time.monotonic() + 15
            while process.poll() is None and time.monotonic() < deadline:
                text = log.read_text(errors='replace')
                match = re.search(r'Sleeve · (http://127\.0\.0\.1:\d+)', text)
                if match:
                    yield match[1]
                    assert process.poll() is None
                    return
                time.sleep(0.05)
            raise RuntimeError(log.read_text(errors='replace'))
        finally:
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()


def submit(page, label, status):
    with page.expect_response(lambda res: res.request.method == 'POST') as sent:
        page.get_by_role('button', name=label, exact=True).click()
    assert sent.value.status == status, (sent.value.url, sent.value.status)


def layout(page):
    page.wait_for_load_state('load')
    page.bring_to_front()
    for width in (320, 390, 768, 1024, 1440):
        page.set_viewport_size({'width': width, 'height': 850})
        # Firefox does not resolve page promises in a script-disabled document.
        deadline = time.monotonic() + 5
        while page.evaluate('document.fonts.status') != 'loaded':
            assert time.monotonic() < deadline, (page.url, width, 'font loading')
            time.sleep(0.025)
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), (
            page.url,
            width,
        )
        assert page.evaluate("""() => {
          for (const selector of ['header', '.actions', '.toolbar', '.records', '.choices']) {
            for (const parent of document.querySelectorAll(selector)) {
              const boxes = Array.from(parent.children).map(el => el.getBoundingClientRect())
              for (let i = 0; i < boxes.length; i++) {
                const a = boxes[i]
                if (boxes.slice(i + 1).some(b =>
                  Math.min(a.right, b.right) > Math.max(a.left, b.left) + 1 &&
                  Math.min(a.bottom, b.bottom) > Math.max(a.top, b.top) + 1)) return false
              }
            }
          }
          return true
        }"""), (page.url, width)
    page.set_viewport_size({'width': 390, 'height': 844})


def exercise(browser, db, javascript):
    errors = []
    with server(db) as base:
        context = browser.new_context(
            base_url=base, java_script_enabled=javascript, reduced_motion='reduce'
        )
        context.set_default_timeout(7500)
        context.on('weberror', lambda error: errors.append(str(error.error)))
        context.on(
            'request', lambda r: errors.append(r.url) if not r.url.startswith(base + '/') else None
        )
        page = context.new_page()
        page.goto('/')
        expect(page.locator('.record')).to_have_count(8)
        expect(page.locator('h1')).to_have_text('Afterglow')
        expect(page.locator('footer')).to_have_text('Built with Plasma in Blood ↗ Tutorial ↗')
        expect(page.locator('footer a').last).to_have_attribute(
            'href', 'https://github.com/plasmaframework/album-editor/blob/main/TUTORIAL.md'
        )
        layout(page)
        page.get_by_role('link', name='Next album').click()
        expect(page.locator('h1')).to_have_text('Inner Orbit')
        page.reload()
        expect(page.locator('h1')).to_have_text('Inner Orbit')
        page.get_by_role('link', name='Previous album').click()
        expect(page.locator('h1')).to_have_text('Afterglow')
        page.get_by_label('Sort albums').select_option('year')
        if not javascript:
            page.get_by_role('button', name='Sort', exact=True).click()
        expect(page.locator('.label strong').first).to_have_text('Inner Orbit')
        search = page.get_by_role('searchbox', name='Search by album, artist or genre')
        for query, count in [('Electronic', 3), ('Low Suns', 1), ('%', 0)]:
            search.fill(query)
            search.press('Enter')
            expect(page.locator('.record')).to_have_count(count)
            assert parse_qs(urlsplit(page.url).query)['q'] == [query]
        expect(page.locator('main h1')).to_have_text('No matches')
        assert ' '.join(page.locator('main').inner_text().split()) == 'No matches Clear search'
        expect(search).to_have_value('%')
        page.get_by_role('link', name='Clear search').click()
        page.get_by_role('link', name='Add album').click()
        layout(page)
        title = 'Morning & <Evening>'
        artist = 'Zoë O’Neil'
        page.get_by_label('Album title').fill(title)
        page.locator('input[name=artist]').fill(artist)
        page.get_by_label('Release year').fill('1400')
        page.get_by_role('combobox', name='Genre').select_option('Jazz')
        page.locator('input[value=petals]').check()
        page.locator('textarea').fill('Side A\nFirst pressing')
        if javascript:
            expect(page.locator('#preview-title')).to_have_text(title)
            expect(page.locator('.proof img')).to_have_attribute('src', base + '/covers/petals.jpg')
        submit(page, 'Save album', 422)
        expect(page.locator('#error-year')).to_be_visible()
        expect(page.get_by_role('alert')).to_contain_text('1877')
        expect(page.get_by_label('Album title')).to_have_value(title)
        expect(page.locator('input[value=petals]')).to_be_checked()
        page.get_by_label('Release year').fill('2001')
        submit(page, 'Save album', 303)
        expect(page.locator('h1')).to_have_text(title)
        expect(page.locator('.notes')).to_have_text('Side A\nFirst pressing')
        saved = urlsplit(page.url).path
        assert re.fullmatch(r'/albums/\d+', saved)
        data = context.request.get(saved + '/data').json()
        assert data['title'] == title and data['cover'] == 'petals' and data['version'] == 1
        layout(page)
        stale = context.new_page()
        stale.goto(saved + '/edit')
        page.get_by_role('link', name='Edit album').click()
        page.get_by_label('Album title').fill('Reissue')
        submit(page, 'Save changes', 303)
        expect(page.locator('h1')).to_have_text('Reissue')
        stale.get_by_label('Album title').fill('Unsaved copy')
        submit(stale, 'Save changes', 409)
        expect(stale.get_by_role('alert')).to_contain_text('out of date')
        expect(stale.get_by_label('Album title')).to_have_value('Unsaved copy')
        expect(stale.get_by_role('button', name='Save changes')).to_have_count(0)
        assert context.request.get(saved + '/data').json()['version'] == 2
        stale.close()
        page.bring_to_front()
        page.get_by_role('link', name='Remove album').click()
        layout(page)
        page.get_by_role('link', name='Keep album').click()
        expect(page.locator('h1')).to_have_text('Reissue')
        assert not errors, errors
        context.close()

    with server(db) as base:
        page = browser.new_page(base_url=base, java_script_enabled=javascript)
        page.goto(saved)
        expect(page.locator('h1')).to_have_text('Reissue')
        page.get_by_role('link', name='Remove album').click()
        submit(page, 'Remove album', 303)
        expect(page.locator('.record')).to_have_count(8)
        assert page.goto(saved).status == 404
        assert page.goto(saved + '/data').status == 404
        page.close()


if __name__ == '__main__':
    with TemporaryDirectory(prefix='sleeve-') as folder, sync_playwright() as pw:
        for engine in (pw.chromium, pw.firefox, pw.webkit):
            browser = engine.launch()
            try:
                for enabled in (True, False):
                    exercise(browser, Path(folder) / f'{engine.name}-{enabled}.sqlite', enabled)
                    print(engine.name, browser.version, 'JS', enabled, 'passed', flush=True)
            finally:
                browser.close()

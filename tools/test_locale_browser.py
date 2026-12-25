"""Exercise the real localized site in Chromium with all external calls blocked."""
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from functools import partial
from threading import Thread
from playwright.sync_api import sync_playwright, expect

class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

root = Path(__file__).resolve().parents[1]
server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Handler, directory=str(root)))
Thread(target=server.serve_forever, daemon=True).start()
base = f'http://127.0.0.1:{server.server_port}'
labels = {'es':'Español','en':'English','fr':'Français','it':'Italiano','ko':'한국어','zh-CN':'简体中文'}
queries = {'es':'lámparas','en':'lamps','fr':'lampes','it':'lampade','ko':'조명','zh-CN':'台灯'}
article = 'articles/5-chic-table-lamps-cozy-home.html'
try:
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        for width in [390, 1440]:
            for lang in labels:
                context = browser.new_context(viewport={'width':width,'height':844})
                # Do not load advertisements, analytics, third-party embeds or affiliate destinations.
                context.route('**/*', lambda route: route.continue_() if route.request.url.startswith(base + '/') else route.abort())
                page = context.new_page()
                with page.expect_response(lambda response: response.url == f'{base}/{lang}/search-index.json' and response.ok):
                    page.goto(f'{base}/{lang}/index.html', wait_until='domcontentloaded')
                expect(page.locator('html')).to_have_attribute('lang', lang)
                expect(page.locator('.pcf-locale a')).to_have_count(6)
                expect(page.locator('.pcf-locale a[aria-current=page]')).to_have_text(labels[lang])
                assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth + 2'), (lang,width,'home width',page.evaluate('document.documentElement.scrollWidth'))
                search = page.locator('#pcf-search-toggle')
                search.click()
                expect(search).to_have_attribute('aria-expanded','true')
                box = page.locator('#pcf-search-input')
                box.fill(queries[lang])
                expect(page.locator('#pcf-search-results a[href$="5-chic-table-lamps-cozy-home.html"]')).to_be_visible()
                box.fill('Calvin Klein')
                expect(page.locator('#pcf-search-results a[href$="10-chic-amazon-accessories.html"]')).to_be_visible()
                box.fill('qzxv-no-results-1234')
                expect(page.locator('#pcf-search-results .pcf-search-hint')).to_be_visible()
                search.click()
                expect(search).to_have_attribute('aria-expanded','false')
                if width == 390:
                    menu = page.locator('.menu-btn')
                    menu.click()
                    expect(menu).to_have_attribute('aria-expanded','true')
                    expect(page.locator('.mobile-nav')).to_be_visible()
                    menu.click()
                    expect(menu).to_have_attribute('aria-expanded','false')
                page.goto(f'{base}/{lang}/{article}', wait_until='domcontentloaded')
                expect(page.locator('html')).to_have_attribute('lang', lang)
                assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth + 2'), (lang,width,'article width',page.evaluate('document.documentElement.scrollWidth'))
                other = 'en' if lang != 'en' else 'es'
                page.locator(f'.pcf-locale a[hreflang="{other}"]').click()
                page.wait_for_url(f'{base}/{other}/{article}')
                expect(page.locator('html')).to_have_attribute('lang', other)
                page.goto(f'{base}/{article}?ref=browser-test#top', wait_until='domcontentloaded')
                page.wait_for_url(f'{base}/{other}/{article}?ref=browser-test#top')
                expect(page.locator('html')).to_have_attribute('lang', other)
                print(f'{lang} {width}px: page width, language switch, localized and product search, empty result, navigation, legacy URL: PASS', flush=True)
                context.close()
        browser.close()
finally:
    server.shutdown()

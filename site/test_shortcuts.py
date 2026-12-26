"""Smoke-test the generated site. Run after build_site.py.
Install playwright and its Chromium browser; optionally set CHROMIUM_EXECUTABLE.
"""
import os
from playwright.sync_api import sync_playwright
from pathlib import Path
import json
from html.parser import HTMLParser
from urllib.parse import unquote, urlparse
out=(Path(__file__).resolve().parent / "_site")
data=json.loads((out/'navigation-index.js').read_text().removeprefix('window.cvcNavigation = ').strip().removesuffix(';'))
class IDs(HTMLParser):
    def __init__(self): super().__init__(); self.ids=set(); self.links=[]
    def handle_starttag(self, tag, attrs):
        d=dict(attrs)
        if 'id' in d: self.ids.add(d['id'])
        self.links += [d[k] for k in ('href','src') if d.get(k)]
for entry in data['entries']:
    path,sep,anchor=entry['path'].partition('#')
    assert (out/path).exists(), entry
    if anchor:
        parser=IDs(); parser.feed((out/path).read_text()); assert anchor in parser.ids, entry
print(f"Validated {len(data['entries'])} search destinations")
pages={}
for path in out.rglob('*.html'):
    pages[path]=IDs(); pages[path].feed(path.read_text())
count,dead=0,[]
for path,seen in pages.items():
    for link in seen.links:
        url=urlparse(link)
        if url.scheme or url.netloc: continue           # another site
        target=(path.parent/unquote(url.path)).resolve() if url.path else path
        count+=1
        if not target.is_file() or (url.fragment and target in pages and unquote(url.fragment) not in pages[target].ids):
            dead.append(f'{path.relative_to(out)} -> {link}')
assert not dead, dead
print(f'Validated {count} links and images inside the site')
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_EXECUTABLE'),args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1280,'height':800})
    errors=[]
    page.on('pageerror',lambda e: errors.append(str(e)))
    home=(out/'index.html').as_uri()
    page.goto(home)
    assert page.locator('#cvc-controls').is_visible()
    page.keyboard.press('/')
    assert page.locator('#cvc-palette').is_visible()
    assert page.locator('#cvc-search').evaluate('(e)=>e===document.activeElement')
    assert page.locator('#cvc-results [role=option]').count()==31
    page.keyboard.type('L01')
    assert page.locator('#cvc-result-0').inner_text().startswith('L01')
    page.keyboard.press('Enter')
    page.wait_for_url('**/guide/1-plan-the-part.html#L01')
    assert page.locator('#L01').is_visible()
    page.keyboard.press('Control+k')
    page.keyboard.type('cadquery')
    assert page.locator('#cvc-results [role=option]').count()>1
    page.keyboard.press('ArrowDown')
    assert page.locator('#cvc-result-1').get_attribute('aria-selected')=='true'
    page.keyboard.press('ArrowUp')
    assert page.locator('#cvc-result-0').get_attribute('aria-selected')=='true'
    page.keyboard.press('Escape')
    assert not page.locator('#cvc-palette').is_visible()
    page.keyboard.press('?')
    assert page.locator('#cvc-help').is_visible()
    page.keyboard.press('Escape')
    assert not page.locator('#cvc-help').is_visible()
    page.locator('body').evaluate('e => e.focus()')
    page.locator('body').evaluate('e => document.activeElement.blur()')
    page.keyboard.press('j')
    page.wait_for_url('**/guide/2-pick-the-tools.html')
    page.keyboard.press('ArrowLeft')
    page.wait_for_url('**/guide/1-plan-the-part.html')
    # Search while typing: shortcut letters remain text; Ctrl+K doesn't dismiss palette.
    page.locator('#cvc-open-search').click()
    page.keyboard.type('jk/?')
    assert page.locator('#cvc-search').input_value()=='jk/?'
    assert page.locator('#cvc-status').inner_text().startswith('No matches')
    page.keyboard.press('Control+k')
    assert page.locator('#cvc-palette').is_visible()
    page.keyboard.press('Escape')
    assert page.locator('#cvc-open-search').evaluate('e=>e===document.activeElement')
    page.locator('#cvc-open-help').click()
    page.mouse.click(1,1)
    assert not page.locator('#cvc-help').is_visible()
    page.locator('#theme').click()
    assert page.locator('html').get_attribute('data-theme')=='light'
    page.reload()
    assert page.locator('html').get_attribute('data-theme')=='light'
    # Native dialog keeps Tab focus inside.
    page.locator('#cvc-open-search').click()
    for _ in range(4):
        page.keyboard.press('Tab')
        assert page.evaluate("!!document.activeElement.closest('#cvc-palette')") or page.evaluate("document.activeElement===document.body")
    page.keyboard.press('Escape')
    page.set_viewport_size({'width':375,'height':667})
    page.locator('#cvc-open-search').click()
    box=page.locator('#cvc-palette').bounding_box()
    assert box['x']>=0 and box['x']+box['width']<=375 and box['y']+box['height']<=667
    page.locator('#cvc-search').fill('L01')
    page.locator('#cvc-result-0').click()
    page.wait_for_url('**/guide/1-plan-the-part.html#L01')
    assert not errors, errors
    print('PASS: search, ID selection, palette arrows, typing, modal focus/close, adjacent navigation, theme persistence, mobile touch selection')
    browser.close()

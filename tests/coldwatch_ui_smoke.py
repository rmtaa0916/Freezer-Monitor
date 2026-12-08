#!/usr/bin/env python3
"""Offline-only Coldwatch browser smoke test. Requires Python Playwright and Chromium.
Run from repo root: python tests/coldwatch_ui_smoke.py --chromium /usr/bin/chromium
Add --spatial to exercise the generated Apps Script presentation as well.
No real Google account, backend, network data, or camera images are used.
"""
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

MOCK = r'''(() => {
  const now=Date.now();
  const row=(age,value,visibility='AVAILABLE_ADVISORY')=>({time:now-age*60000,clock:null,age:10.2,capture:'INTEGRATED_CHECK_COMPLETE',alignment:'ALIGNMENT_OK',score:.99,visibility,value,revision:1,events:[],reason:'NO_ERROR'});
  const cases={normal:[row(0,82)],critical:[row(0,79)],recovering:[row(0,null,'RECOVERING')],unavailable:[row(0,null,'TEMPORARILY_UNAVAILABLE')],delayed:[row(11,82)],stale:[row(16,82)],future:[row(-2,82)],empty:[],error:[]};
  window.__cwSmoke={state:'normal',requests:0};
  function runner(ok,fail){return {withSuccessHandler:f=>runner(f,fail),withFailureHandler:f=>runner(ok,f),getFreezerDashboard(){window.__cwSmoke.requests++;queueMicrotask(()=>{const s=window.__cwSmoke.state;if(s==='error'){fail(new Error('DASHBOARD_ACCESS_DENIED'));return;}ok({version:1,generatedAt:now,threshold:79,intervalMinutes:5,source:'synthetic-test',rows:cases[s]});});}};}
  window.google={script:{run:runner()}};
})();'''
EXPECTED = {
    'normal': ('Available', '82', 'good'),
    'critical': ('Check freezer', '79', 'bad'),
    'recovering': ('Reading unavailable', '—', 'warn'),
    'unavailable': ('Reading unavailable', '—', 'warn'),
    'delayed': ('Update delayed', '—', 'warn'),
    'stale': ('No recent readings', '—', 'bad'),
    'future': ('Time mismatch', '—', 'warn'),
    'empty': ('Waiting for reading', '—', 'warn'),
    'error': ('Connection lost', '—', 'bad'),
}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--html', type=Path, help='HTML artifact to exercise; defaults to the existing dashboard or generated spatial artifact')
    parser.add_argument('--spatial', action='store_true', help='Exercise the generated Apps Script-compatible spatial bundle and its existing 2D dashboard')
    parser.add_argument('--chromium', help='Path to locally installed Chromium; omit for Playwright bundled browser')
    parser.add_argument('--screenshots', type=Path, help='Optional local synthetic screenshots directory')
    args = parser.parse_args()
    default_html = Path('webapp/coldwatch/spatial/dist/apps-script/Index.html') if args.spatial else Path('webapp/coldwatch/Index.html')
    html = (args.html or default_html).read_text(encoding='utf-8')
    if '<head>' not in html:
        raise ValueError('Expected the Coldwatch HTML head')
    fixture = html.replace('<head>', '<head><script>' + MOCK + '</script>', 1)
    total = 0
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True, executable_path=args.chromium)
        try:
            for width in (360, 768, 1024, 1440):
                for theme in ('light', 'dark'):
                    for motion in ('no-preference', 'reduce'):
                        ctx = browser.new_context(viewport={'width':width,'height':900}, reduced_motion=motion, service_workers='block')
                        errors, blocked = [], []
                        def route_request(route):
                            blocked.append(route.request.url)
                            route.abort()
                        ctx.route('**/*', route_request)
                        page = ctx.new_page()
                        page.on('pageerror', lambda exc: errors.append(str(exc)))
                        page.clock.set_fixed_time(datetime(2026, 1, 1, 0, 0, tzinfo=timezone.utc))
                        page.set_content(fixture)
                        expect(page.locator('#health')).to_have_text('Available')
                        if theme == 'dark':
                            page.locator('#theme').click()
                        expect(page.locator('html')).to_have_attribute('data-theme', theme)
                        for state, (health, value, tone) in EXPECTED.items():
                            before = page.evaluate('window.__cwSmoke.requests')
                            page.evaluate('(state)=>window.__cwSmoke.state=state', state)
                            page.locator('#refresh').click()
                            page.wait_for_function('(n)=>window.__cwSmoke.requests>n', arg=before)
                            expect(page.locator('#refresh')).to_be_enabled()
                            expect(page.locator('#health')).to_have_text(health)
                            expect(page.locator('#value')).to_have_text(value)
                            expect(page.locator('#hero')).to_have_attribute('data-tone', tone)
                            expect(page.locator('#cameraImage')).to_be_hidden()
                            expect(page.locator('#cameraOverlay')).to_be_hidden()
                            expect(page.locator('#zoomCamera')).to_be_disabled()
                            if args.spatial:
                                expect(page.locator('#cw-value')).to_have_text(value)
                                expect(page.locator('#cw-reading-state')).to_have_text(health)
                                expect(page.locator('#cw-signal')).to_contain_text('CONNECTION LOST' if state == 'error' else health.upper())
                            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'), (width, theme, state, 'overflow')
                            assert not errors and not blocked, (errors, blocked)
                            if args.screenshots and state in ('normal','critical','unavailable'):
                                args.screenshots.mkdir(parents=True,exist_ok=True)
                                page.screenshot(path=str(args.screenshots/f'{width}-{theme}-{motion}-{state}.png'), full_page=True, animations='disabled')
                            total += 1
                        ctx.close()
            print(json.dumps({'browser':browser.version,'cases_passed':total,'data':'synthetic only','scope':'spatial Apps Script bundle and its 2D dashboard' if args.spatial else 'offline checkout HTML, mock Apps Script; not production integration'}))
        finally:
            browser.close()

if __name__ == '__main__':
    main()

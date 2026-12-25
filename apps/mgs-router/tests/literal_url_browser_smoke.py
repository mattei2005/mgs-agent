import json
import sys

from playwright.sync_api import expect, sync_playwright

fixture = json.load(sys.stdin)
origin, literal = fixture['url'], fixture['literal']
assert origin.startswith('http://127.0.0.1:')
with sync_playwright() as playwright:
    browser = playwright.chromium.launch()
    page = browser.new_page()
    page.context.add_cookies([{'name': 'mgs_session', 'value': fixture['session'], 'url': origin}])
    page.goto(origin + '/admin#destinations', wait_until='networkidle')
    page.get_by_role('button', name='Landing Pages', exact=True).click()
    page.get_by_role('button', name='Sms QA', exact=True).click()
    expect(page.locator('#destination-impact')).to_contain_text('1 rota(s)')
    expect(page.locator('#catalog-url-hint')).to_contain_text('{{placement}}')
    field = page.locator('#catalog-url')
    field.fill(literal)
    page.once('dialog', lambda dialog: dialog.accept())
    with page.expect_response(lambda response: response.url.endswith('/api/routes') and response.request.method == 'POST') as saved:
        page.locator('#save-destination').click()
    assert saved.value.status == 200
    page.reload(wait_until='networkidle')
    page.get_by_role('button', name='Landing Pages', exact=True).click()
    page.get_by_role('button', name='Sms QA', exact=True).click()
    expect(field).to_have_value(literal)
    config = page.request.get(origin + '/api/routes').json()
    assert config['catalog'][0]['url'] == config['routes'][0]['destination'] == literal
    browser.close()
print('Chromium: existing landing edit, impact confirmation, API save and literal after reload')

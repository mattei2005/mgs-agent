"""Exercise the real collector function with an isolated browser fixture."""
import ast
import asyncio
import json
import os
import tempfile
import unittest
import urllib.parse
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from unittest.mock import patch

class CollectorLifecycleTest(unittest.IsolatedAsyncioTestCase):
    async def run_case(self, fail=False):
        source = Path('/root/mgs-agent/work/dtr-sb-id-audit-20260705.py').read_text()
        node = next(n for n in ast.parse(source).body if isinstance(n, ast.AsyncFunctionDef) and n.name == '_get_sb_leased')
        scope = {'asyncio': asyncio, 'Path': Path, 'os': os, 'urllib': SimpleNamespace(parse=urllib.parse)}
        events = []
        listeners = {}
        closed = False
        class Req:
            url = 'https://api.jbfdigital.com.br/company'
            async def all_headers(self):
                try:
                    await asyncio.sleep(.02)
                    if closed:
                        raise AssertionError('read after browser close')
                    events.append('headers_read')
                    return {'authorization': 'fixture-not-a-real-secret'}
                finally:
                    events.append('headers_finished')
        class Response:
            status = 200
            def __init__(self, data): self.data = data
            async def json(self): return self.data
        class Page:
            def on(self, event, callback): listeners[event] = callback
            def remove_listener(self, event, callback):
                listeners.pop(event, None)
                events.append('listener_removed')
            async def goto(self, *a, **k):
                listeners['request'](Req())
                await asyncio.sleep(.001)
                if fail: raise RuntimeError('fixture navigation failed')
            async def wait_for_timeout(self, *a): await asyncio.sleep(.03)
        page = Page()
        class Context:
            request: Any = None
            async def new_page(self): return page
            async def get(self, *a, **k):
                self_test.assertNotIn('request', listeners)
                return Response([{'ID': i} for i in range(2500)])
            async def storage_state(self, path): Path(path).write_text('{}')
        context = Context()
        context.request = context
        self_test = self
        class Browser:
            async def new_context(self, **k): return context
            async def close(self):
                nonlocal closed
                self_test.assertNotIn('request', listeners)
                self_test.assertIn('headers_finished', events)
                closed = True
                events.append('browser_closed')
        class Playwright:
            chromium: Any = None
            async def launch(self, **k): return Browser()
            async def __aenter__(self): return self
            async def __aexit__(self, *a): pass
        p = Playwright()
        p.chromium = p
        async def probe(ctx, page, headers, ready):
            await ready.wait()
            return Response([{'name': n, 'publishers': [{'publisherId': n, 'active': True}]} for n in ['digital-trust', 'digital-trust-2']]), headers.copy()
        scope['company_probe'] = probe
        with tempfile.TemporaryDirectory() as d, patch('playwright.async_api.async_playwright', return_value=p):
            scope['SB_STATE'] = str(Path(d) / 'state.json')
            exec(compile(ast.Module(body=[node], type_ignores=[]), '<collector-fixture>', 'exec'), scope)
            if fail:
                with self.assertRaisesRegex(RuntimeError, 'fixture navigation failed'):
                    await scope['_get_sb_leased']()
            else:
                pubs, rows = await scope['_get_sb_leased']()
                self.assertEqual(len(pubs), 2)
                self.assertEqual(len(rows), 2500)
        self.assertTrue(closed)
        self.assertLess(events.index('headers_finished'), events.index('browser_closed'))

    async def test_success_drains_callbacks_before_close(self):
        await self.run_case()

    async def test_failure_cancels_and_drains_before_close(self):
        await self.run_case(fail=True)

if __name__ == '__main__': unittest.main()

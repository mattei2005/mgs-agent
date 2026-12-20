from __future__ import annotations

import datetime as dt
import email.message
import fcntl
import importlib.util
import io
import json
import os
import shutil
import subprocess
import tarfile
import tempfile
import threading
import time
import unittest
import urllib.error
import zipfile
from pathlib import Path
from unittest.mock import patch

SCRIPT = Path('/root/mgs-agent/scripts/mgs-offsite-backup.py')
spec = importlib.util.spec_from_file_location('mgs_offsite_backup', SCRIPT)
assert spec is not None and spec.loader is not None
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


class OffsiteBackupTests(unittest.TestCase):
    def test_full_peak_uses_measured_components_bundle_and_ciphertext(self):
        config = {'profiles': ['zeus', 'atena', 'ares']}
        full = {'status': 'PASS', 'mode': 'full', 'remote_size_bytes': 50,
                'bundle': {'bundle_size_bytes': 48, 'components': [{'size_bytes': n} for n in range(4, 10)]}}
        with patch.object(mod, 'state_load', return_value={'last_success': {'full': full}}):
            self.assertEqual(mod.full_backup_previous_peak(config), 137)
            full['bundle']['components'][-1]['size_bytes'] = True
            self.assertIsNone(mod.full_backup_previous_peak(config))
        with patch.object(mod, 'state_load', return_value={'last_success': {}}):
            self.assertIsNone(mod.full_backup_previous_peak(config))

    def test_full_backup_stops_before_collecting_or_contacting_drive(self):
        free = mod.FULL_BACKUP_RESERVE_BYTES + 99
        with patch.object(mod, 'load_config', return_value={}), \
                patch.object(mod, 'acquire_lock') as lock, \
                patch.object(mod, 'full_backup_previous_peak', return_value=100), \
                patch.object(mod.shutil, 'disk_usage') as disk, \
                patch.object(mod.tempfile, 'TemporaryDirectory') as work, \
                patch.object(mod, 'build_bundle') as collect, \
                patch.object(mod, 'drive_client') as drive, \
                patch.object(mod, 'append_event') as audit:
            disk.return_value.free = free
            with self.assertRaisesRegex(mod.FullBackupSpaceError, f'component collection; available_bytes={free}'):
                mod.backup('full')
            disk.assert_called_once_with(mod.REPO / 'tmp')
            audit.assert_called_once()
            self.assertEqual(audit.call_args.args[1], 'backup_failure')
            work.assert_not_called()
            collect.assert_not_called()
            drive.assert_not_called()
            lock.return_value.close.assert_called_once()

    def test_bundle_space_check_counts_only_remaining_artifacts(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as raw:
            work = Path(raw)

            def component(path):
                path.write_bytes(b'data')
                return {}

            with patch.object(mod, 'run_hermes_backup', side_effect=lambda p, m, path: component(path)), \
                    patch.object(mod, 'build_mgs_zip', side_effect=lambda m, path, w: component(path)), \
                    patch.object(mod, 'finance_infra_component', side_effect=component), \
                    patch.object(mod, 'finance_dump_component', side_effect=component), \
                    patch.object(mod, 'require_full_backup_space', side_effect=mod.FullBackupSpaceError) as check:
                with self.assertRaises(mod.FullBackupSpaceError):
                    mod.build_bundle('full', work, {'profiles': ['zeus', 'atena', 'ares']})
                check.assert_called_once_with(work, 'bundle assembly', 48)
                self.assertFalse((work / 'mgs-dr-full-bundle.zip').exists())
                check.reset_mock()
                bundle, _ = mod.build_bundle('quick', work, {'profiles': ['zeus']})
                self.assertTrue(bundle.is_file())
                check.assert_not_called()

    def test_full_backup_rechecks_real_bundle_size_before_encryption(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as raw:
            work = Path(raw)
            bundle = work / 'bundle.zip'
            bundle.write_bytes(b'bundle')
            with patch.object(mod, 'load_config', return_value={}), \
                    patch.object(mod, 'acquire_lock'), \
                    patch.object(mod, 'full_backup_previous_peak', return_value=None), \
                    patch.object(mod.tempfile, 'TemporaryDirectory') as tmp, \
                    patch.object(mod, 'build_bundle', return_value=(bundle, {})), \
                    patch.object(mod, 'require_full_backup_space', side_effect=mod.FullBackupSpaceError) as check, \
                    patch.object(mod, 'encrypt_bundle') as encrypt, \
                    patch.object(mod, 'append_event'):
                tmp.return_value.__enter__.return_value = raw
                with self.assertRaises(mod.FullBackupSpaceError):
                    mod.backup('full')
                check.assert_called_once_with(work, 'encryption', 6)
                encrypt.assert_not_called()

    def upload_fixture(self, replies):
        calls = []
        class Response:
            headers = {'Location': 'https://upload.invalid/same-session'}
            def __enter__(self): return self
            def __exit__(self, *args): pass
            def read(self): return b'{"id":"same-slot"}'
        def open_url(req, **kwargs):
            calls.append(req)
            if len(calls) == 1: return Response()
            reply = replies.pop(0)
            if isinstance(reply, Exception): raise reply
            return Response()
        return calls, open_url

    def upload_error(self, code, **headers):
        message = email.message.Message()
        for key, value in headers.items(): message[key] = value
        return urllib.error.HTTPError('https://upload.invalid/same-session', code, 'fixture', message, None)

    def run_upload_fixture(self, replies):
        calls, opener = self.upload_fixture(replies)
        with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as raw:
            path = Path(raw) / 'fixture.gpg'; path.write_bytes(b'abcd')
            with patch.object(mod.urllib.request, 'urlopen', side_effect=opener), patch.object(mod.time, 'sleep') as sleep:
                result = mod.Drive('fixture').upload_resumable('parent', path, tier='hourly', mode='quick', sha256='fixture')
        return result, calls, sleep

    def test_upload_500_probes_committed_offset_before_resuming(self):
        result, calls, sleep = self.run_upload_fixture([
            self.upload_error(500, **{'Retry-After': '7'}),
            self.upload_error(308, Range='bytes=0-1'), None])
        self.assertEqual(result['id'], 'same-slot')
        self.assertEqual([r.get_method() for r in calls], ['POST', 'PUT', 'PUT', 'PUT'])
        self.assertEqual(calls[2].get_header('Content-range'), 'bytes */4')
        self.assertEqual(calls[3].get_header('Content-range'), 'bytes 2-3/4')
        self.assertEqual(calls[3].data, b'cd')
        sleep.assert_called_once_with(7.0)

    def test_upload_ambiguous_final_is_read_back_without_data_replay(self):
        result, calls, _ = self.run_upload_fixture([self.upload_error(503), None])
        self.assertEqual(result['id'], 'same-slot')
        self.assertEqual(len(calls), 3)
        self.assertEqual(calls[-1].data, b'')

    def test_upload_timeout_probes_before_data_replay(self):
        _, calls, _ = self.run_upload_fixture([TimeoutError(), self.upload_error(308), None])
        self.assertEqual(calls[2].data, b'')
        self.assertEqual(calls[3].data, b'abcd')

    def test_upload_rejects_impossible_committed_offset(self):
        with self.assertRaisesRegex(RuntimeError, 'invalid committed range'):
            self.run_upload_fixture([self.upload_error(500), self.upload_error(308, Range='bytes=0-9')])

    def test_upload_status_failure_stops_after_five_probes(self):
        with self.assertRaisesRegex(RuntimeError, 'after five probes'):
            self.run_upload_fixture([self.upload_error(500)] + [self.upload_error(503) for _ in range(5)])

    def test_upload_long_cooldown_is_not_shortened(self):
        with self.assertRaisesRegex(RuntimeError, 'cooldown pending; Retry-After=120'):
            self.run_upload_fixture([self.upload_error(429, **{'Retry-After': '120'})])

    def test_upload_no_progress_is_bounded(self):
        with self.assertRaisesRegex(RuntimeError, 'no progress after five'):
            self.run_upload_fixture([self.upload_error(308) for _ in range(5)])

    def test_restore_staging_is_released_before_sequential_profile_imports(self) -> None:
        with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as raw:
            root = Path(raw)
            components = []
            for name in ('hermes-zeus', 'hermes-atena', 'mgs-agent'):
                path = root / f'{name}.zip'
                with zipfile.ZipFile(path, 'w') as archive:
                    if name == 'mgs-agent':
                        archive.writestr('mgs-agent/context/mgs-os-map.md', 'fixture map')
                        archive.writestr('mgs-agent/data/knowledge-registry.json', '{"entries": []}')
                        archive.writestr('mgs-agent/data/knowledge-regression-cases.json', '{"cases": []}')
                    else:
                        archive.writestr('config.yaml', 'model: {}')
                components.append({'component': name, 'filename': path.name,
                                   'size_bytes': path.stat().st_size, 'sha256': mod.sha256_file(path)})
            source = root / 'source.zip'
            with zipfile.ZipFile(source, 'w') as archive:
                archive.writestr('manifest.json', json.dumps({'mode': 'full', 'components': components}))
                for row in components:
                    archive.write(root / row['filename'], row['filename'])
            metadata = {'name': 'fixture.zip.gpg', 'size': str(source.stat().st_size),
                        'md5Checksum': mod.md5_file(source),
                        'appProperties': {'mgs_dr': 'true', 'sha256': mod.sha256_file(source)}}
            config = {'state_path': str(root / 'state.json'), 'lock_path': str(root / 'dr.lock'),
                      'profiles': ['zeus', 'atena']}
            class Drive:
                def metadata(self, remote_id):
                    return metadata
                def download(self, remote_id, destination):
                    shutil.copyfile(source, destination)
            def gpg(command, **kwargs):
                if '--decrypt' in command:
                    shutil.copyfile(command[-1], command[command.index('--output') + 1])
                return subprocess.CompletedProcess(command, 0)
            previous = []
            def profile_import(profile, component, sandbox):
                work = component.parent.parent
                self.assertEqual(list(work.glob('transport-*')), [])
                self.assertTrue(all(not path.exists() for path in previous))
                previous.append(sandbox)
                (sandbox / f'hermes-{profile}').mkdir()
                return {'profile': profile, 'imported': True}
            with patch.object(mod, 'load_config', return_value=config), \
                 patch.object(mod, 'drive_client', return_value=Drive()), \
                 patch.object(mod, 'validate_drive_root'), \
                 patch.object(mod, 'private_backup_key', return_value='fixture key'), \
                 patch.object(mod.subprocess, 'run', side_effect=gpg), \
                 patch.object(mod, 'validate_restored_profile', side_effect=profile_import), \
                 patch.object(mod, 'append_event'), \
                 patch.dict(os.environ, {'TMPDIR': str(root)}):
                result = mod.restore_test('fixture-id')
            self.assertEqual(result['status'], 'PASS')
            self.assertEqual([p['profile'] for p in result['profiles']], ['zeus', 'atena'])
            self.assertTrue(all(not path.exists() for path in previous))
            self.assertEqual(list(root.glob('mgs-dr-restore-*')), [])
            self.assertEqual(json.loads((root / 'state.json').read_text())['last_restore_attempt']['status'], 'PASS')

    def test_import_failure_reports_disk_reason_without_raw_output(self) -> None:
        failed = subprocess.CompletedProcess([], 1, 'No space left on device; fixture-sensitive-value', '')
        with patch.object(mod.subprocess, 'run', return_value=failed):
            with self.assertRaisesRegex(RuntimeError, 'insufficient staging disk space') as caught:
                mod.validate_restored_profile('zeus', Path('fixture.zip'), Path('fixture-root'))
        self.assertNotIn('fixture-sensitive-value', str(caught.exception))

    def test_default_lock_budget_survives_full_backup_overlap(self) -> None:
        with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as raw:
            # Simulate release after 1050s: the former 600s budget failed here.
            clock = [0.0]
            attempts = [0]

            def try_lock(handle, flags):
                attempts[0] += 1
                if attempts[0] <= 3:
                    raise BlockingIOError('full backup owns lock')

            def advance(seconds):
                clock[0] += 350.0

            with patch.object(mod.time, 'monotonic', side_effect=lambda: clock[0]), \
                 patch.object(mod.time, 'sleep', side_effect=advance), \
                 patch.object(mod.fcntl, 'flock', side_effect=try_lock):
                acquired = mod.acquire_lock({'lock_path': str(Path(raw) / 'backup.lock')})
                acquired.close()
            self.assertEqual(clock[0], 1050.0)
            self.assertEqual(attempts[0], 4)

    def test_default_lock_budget_remains_bounded(self) -> None:
        with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as raw:
            clock = [0.0]

            def advance(seconds):
                clock[0] += 600.0

            with patch.object(mod.time, 'monotonic', side_effect=lambda: clock[0]), \
                 patch.object(mod.time, 'sleep', side_effect=advance), \
                 patch.object(mod.fcntl, 'flock', side_effect=BlockingIOError('held')):
                with self.assertRaisesRegex(RuntimeError, 'lock wait exceeded 1800s'):
                    mod.acquire_lock({'lock_path': str(Path(raw) / 'backup.lock')})
            self.assertEqual(clock[0], 1800.0)

    def test_quick_backup_waits_out_measured_full_overlap(self) -> None:
        class CollectionReached(Exception):
            pass

        with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as raw:
            config = {'lock_path': str(Path(raw) / 'backup.lock')}
            for release_at in (1854.0, 2101.0):
                with self.subTest(release_at=release_at):
                    clock = [0.0]

                    def try_lock(handle, flags):
                        self.assertEqual(flags, fcntl.LOCK_EX | fcntl.LOCK_NB)
                        if clock[0] < release_at:
                            raise BlockingIOError('full backup owns lock')

                    def advance(seconds):
                        clock[0] += seconds

                    with patch.object(mod, 'load_config', return_value=config), \
                            patch.object(mod.time, 'monotonic', side_effect=lambda: clock[0]), \
                            patch.object(mod.time, 'sleep', side_effect=advance), \
                            patch.object(mod.fcntl, 'flock', side_effect=try_lock), \
                            patch.object(mod.tempfile, 'TemporaryDirectory') as workspace, \
                            patch.object(mod, 'build_bundle', side_effect=CollectionReached) as collect, \
                            patch.object(mod, 'drive_client') as drive, patch.object(mod, 'append_event'):
                        workspace.return_value.__enter__.return_value = raw
                        if release_at == 1854.0:
                            with self.assertRaises(CollectionReached):
                                mod.backup('quick', apply_retention_policy=False)
                            self.assertEqual(clock[0], 1854.0)
                            collect.assert_called_once()
                        else:
                            with self.assertRaisesRegex(RuntimeError, 'lock wait exceeded 2100s'):
                                mod.backup('quick', apply_retention_policy=False)
                            self.assertEqual(clock[0], 2100.0)
                            workspace.assert_not_called()
                            collect.assert_not_called()
                        drive.assert_not_called()

    def test_lock_waits_for_real_holder_without_truncating(self) -> None:
        with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as raw:
            lock_path = Path(raw) / 'backup.lock'
            lock_path.write_text('holder marker')
            holder = lock_path.open('a')
            fcntl.flock(holder, fcntl.LOCK_EX | fcntl.LOCK_NB)
            release = threading.Timer(0.05, holder.close)
            release.start()
            try:
                started = time.monotonic()
                acquired = mod.acquire_lock({'lock_path': str(lock_path)}, timeout_seconds=0.3)
                try:
                    self.assertGreaterEqual(time.monotonic() - started, 0.05)
                    self.assertEqual(lock_path.read_text(), 'holder marker')
                    with lock_path.open('a') as contender:
                        with self.assertRaises(BlockingIOError):
                            fcntl.flock(contender, fcntl.LOCK_EX | fcntl.LOCK_NB)
                finally:
                    acquired.close()
            finally:
                release.join()
                holder.close()

    def test_lock_timeout_preserves_holder_and_can_retry(self) -> None:
        with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as raw:
            lock_path = Path(raw) / 'backup.lock'
            config = {'lock_path': str(lock_path)}
            with lock_path.open('a') as holder:
                fcntl.flock(holder, fcntl.LOCK_EX | fcntl.LOCK_NB)
                started = time.monotonic()
                with self.assertRaisesRegex(RuntimeError, 'lock wait exceeded 0.03s'):
                    mod.acquire_lock(config, timeout_seconds=0.03)
                self.assertLess(time.monotonic() - started, 1.0)
                with lock_path.open('a') as contender:
                    with self.assertRaises(BlockingIOError):
                        fcntl.flock(contender, fcntl.LOCK_EX | fcntl.LOCK_NB)
            acquired = mod.acquire_lock(config, timeout_seconds=0)
            acquired.close()

    def test_lock_io_error_closes_handle_without_retry(self) -> None:
        with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as raw:
            lock_path = Path(raw) / 'backup.lock'
            handle = lock_path.open('a')
            with patch.object(mod.Path, 'open', return_value=handle), \
                 patch.object(mod.fcntl, 'flock', side_effect=OSError('fixture I/O failure')), \
                 patch.object(mod.time, 'sleep') as sleep:
                with self.assertRaisesRegex(OSError, 'fixture I/O failure'):
                    mod.acquire_lock({'lock_path': str(lock_path)})
                self.assertTrue(handle.closed)
                sleep.assert_not_called()

    def test_full_tier_classification(self) -> None:
        self.assertEqual(mod.classify_full_tier(dt.datetime(2026, 8, 1, tzinfo=dt.timezone.utc)), 'monthly')
        self.assertEqual(mod.classify_full_tier(dt.datetime(2026, 7, 19, tzinfo=dt.timezone.utc)), 'weekly')
        self.assertEqual(mod.classify_full_tier(dt.datetime(2026, 7, 20, tzinfo=dt.timezone.utc)), 'daily')

    def test_skip_large_and_transient_data(self) -> None:
        self.assertTrue(mod.is_skipped_rel(Path('data/generated/asset.png')))
        self.assertTrue(mod.is_skipped_rel(Path('data/ares/creative-inventory/frames/a.jpg')))
        self.assertTrue(mod.is_skipped_rel(Path('data/ares/creative-ops/ready/a.mp4')))
        self.assertTrue(mod.is_skipped_rel(Path('tmp/test.json')))
        self.assertFalse(mod.is_skipped_rel(Path('data/knowledge-registry.json')))

    def test_quick_inventory_has_continuity_sources(self) -> None:
        names = {arc.as_posix() for _, arc in mod.iter_mgs_files('quick')}
        self.assertIn('mgs-agent/context/knowledge-governance.md', names)
        self.assertIn('mgs-agent/data/agent-checkpoints.json', names)
        self.assertIn('mgs-agent/data/knowledge-registry.json', names)
        self.assertIn('mgs-agent/config/backup/mgs-dr-backup-public.asc', names)

    def test_full_inventory_excludes_binary_assets_and_secret_backups(self) -> None:
        rows = list(mod.iter_mgs_files('full'))
        rels = {src.relative_to(mod.REPO).as_posix() for src, _ in rows}
        self.assertIn('context/mgs-os-map.md', rels)
        self.assertIn('scripts/mgs-knowledge-control.py', rels)
        self.assertIn('.env', rels)
        self.assertIn('apps/finance-system/server.mjs', rels)
        self.assertNotIn('apps/finance-system/private/source.json', rels)
        self.assertNotIn('apps/finance-system/node_modules/express/package.json', rels)
        self.assertIn('reports/finance-full-audit-1548812376290234451.md', rels)
        self.assertTrue(all(not rel.startswith('data/generated/') for rel in rels))
        self.assertTrue(all(not rel.startswith('data/ares/creative-inventory/') for rel in rels))
        self.assertTrue(all(not Path(rel).name.startswith('.env.bak') for rel in rels))
        self.assertTrue(all(not (rel.startswith('data/') and Path(rel).suffix.lower() not in mod.MGS_DATA_SUFFIXES) for rel in rels))

    def test_safe_zip_rejects_path_traversal(self) -> None:
        import tempfile
        with tempfile.TemporaryDirectory() as raw:
            tmp_path = Path(raw)
            good = tmp_path / 'good.zip'
            with zipfile.ZipFile(good, 'w') as archive:
                archive.writestr('safe/file.txt', 'ok')
            mod.safe_zip(good)

            bad = tmp_path / 'bad.zip'
            with zipfile.ZipFile(bad, 'w') as archive:
                archive.writestr('../escape.txt', 'bad')
            with self.assertRaisesRegex(RuntimeError, 'unsafe zip member'):
                mod.safe_zip(bad)

    def test_registered_reports_survive_nested_and_absolute_paths(self) -> None:
        with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as raw:
            repo = Path(raw) / 'repo'
            nested = repo / 'data/ares/meta-ads/reports/example/report.md'
            absolute = repo / 'reports/absolute.md'
            unrelated = repo / 'reports/unregistered.md'
            outside = Path(raw) / 'reports/outside.md'
            linked = repo / 'reports/linked.md'
            oversized = repo / 'reports/oversized.txt'
            binary = repo / 'reports/image.png'
            for path in (nested, absolute, unrelated, outside, oversized, binary):
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text('fixture')
            with oversized.open('wb') as handle:
                handle.truncate(10 * 1024 * 1024 + 1)
            linked.symlink_to(absolute)
            registry = repo / 'data/knowledge-registry.json'
            registry.parent.mkdir(parents=True, exist_ok=True)
            registry.write_text(json.dumps({'entries': [
                {'canonical_source': nested.relative_to(repo).as_posix()},
                {'canonical_source': str(absolute)},
                {'canonical_source': str(outside)},
                {'canonical_source': linked.relative_to(repo).as_posix()},
                {'canonical_source': oversized.relative_to(repo).as_posix()},
                {'canonical_source': binary.relative_to(repo).as_posix()},
            ]}))
            with patch.object(mod, 'REPO', repo):
                rows = list(mod.iter_mgs_files('full'))
            rels = {src.relative_to(repo).as_posix() for src, _ in rows}
            self.assertIn(nested.relative_to(repo).as_posix(), rels)
            self.assertIn(absolute.relative_to(repo).as_posix(), rels)
            self.assertNotIn(unrelated.relative_to(repo).as_posix(), rels)
            self.assertNotIn(linked.relative_to(repo).as_posix(), rels)
            self.assertNotIn(oversized.relative_to(repo).as_posix(), rels)
            self.assertNotIn(binary.relative_to(repo).as_posix(), rels)

    def test_live_registered_local_reports_are_in_full_inventory(self) -> None:
        selected = {src.resolve() for src, _ in mod.iter_mgs_files('full')}
        registry = json.loads((mod.REPO / 'data/knowledge-registry.json').read_text())
        for entry in registry['entries']:
            source = Path(entry['canonical_source'])
            path = source if source.is_absolute() else mod.REPO / source
            resolved = path.resolve()
            if resolved.is_relative_to(mod.REPO) and 'reports' in resolved.relative_to(mod.REPO).parts[:-1]:
                with self.subTest(source=str(source)):
                    self.assertIn(resolved, selected)

    def test_full_backup_captures_registered_plugin_readme_and_rejects_missing_source(self) -> None:
        with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as raw:
            root = Path(raw)
            repo = root / 'repo'
            readme = Path('plugins/test-plugin/README.md')
            unregistered = Path('plugins/unregistered/README.md')
            implementation = readme.with_name('plugin.php')
            for rel in (readme, unregistered, implementation):
                path = repo / rel
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text('fixture source')
            registry = repo / 'data/knowledge-registry.json'
            registry.parent.mkdir()
            registry.write_text(json.dumps({'entries': [
                {'canonical_source': readme.as_posix()},
                {'canonical_source': str(repo / readme)},
                {'canonical_source': 'https://example.org/reference'},
                {'canonical_source': str(root / 'other-component')},
            ]}))
            (registry.parent / 'knowledge-regression-cases.json').write_text('{"cases": []}')
            output = root / 'full.zip'
            with patch.object(mod, 'REPO', repo), patch.object(mod, 'add_runtime_metadata'):
                mod.build_mgs_zip('full', output, root)
                with zipfile.ZipFile(output) as archive:
                    self.assertEqual(archive.read(f'mgs-agent/{readme}'), b'fixture source')
                    self.assertNotIn(f'mgs-agent/{unregistered}', archive.namelist())
                    self.assertNotIn(f'mgs-agent/{implementation}', archive.namelist())
                # Reproduce an archive missing the registered README while the live file exists.
                with patch.object(mod, 'iter_mgs_files', return_value=(
                    (src, member) for src, member in mod.iter_mgs_files('full') if src != repo / readme
                )):
                    with self.assertRaisesRegex(RuntimeError, 'missing 1 repository knowledge source.*README.md'):
                        mod.build_mgs_zip('full', output, root)
                self.assertTrue((repo / readme).is_file())

    def test_archive_skips_file_deleted_after_inventory(self) -> None:
        import tempfile
        with tempfile.TemporaryDirectory() as raw:
            tmp_path = Path(raw)
            vanished = tmp_path / 'vanished.md'
            output = tmp_path / 'output.zip'
            vanished.write_text('transient cron output')
            vanished.unlink()
            with zipfile.ZipFile(output, 'w') as archive:
                self.assertFalse(mod.archive_write_if_present(archive, vanished, 'cron/output/vanished.md'))
            with zipfile.ZipFile(output) as archive:
                self.assertEqual(archive.namelist(), [])

    def test_monitor_fails_on_newer_restore_failure(self) -> None:
        import json
        import tempfile
        with tempfile.TemporaryDirectory() as raw:
            state = Path(raw) / 'state.json'
            now = mod.iso_now()
            state.write_text(json.dumps({
                'last_success': {'quick': {'created_at_utc': now}, 'full': {'created_at_utc': now}},
                'last_restore_test': {'tested_at_utc': '2026-09-06T09:47:34+00:00'},
                'last_restore_attempt': {'status': 'FAIL', 'tested_at_utc': '2026-09-13T09:48:27+00:00'},
            }))
            with patch.object(mod, 'load_config', return_value={'state_path': str(state), 'monitor': {'max_quick_age_hours': 2, 'max_full_age_hours': 36, 'max_restore_age_days': 8}}):
                healthy, issues = mod.monitor()
            self.assertFalse(healthy)
            self.assertIn('restore test mais recente falhou', issues)

    def test_materialized_restore_database_name_is_fail_closed(self) -> None:
        self.assertEqual(mod.validate_restore_database_name('mgs_finance_dr_1548835136693600328'), 'mgs_finance_dr_1548835136693600328')
        for value in ('mgs_finance', 'postgres', 'mgs_finance_dr_bad-name', 'mgs_finance_dr_x', 'MGS_FINANCE_DR_1548835136693600328'):
            with self.assertRaises(ValueError):
                mod.validate_restore_database_name(value)

    def test_finance_infrastructure_tar_is_path_safe(self) -> None:
        import tempfile
        with tempfile.TemporaryDirectory() as raw:
            payload=b'unit'
            good=Path(raw)/'good.tar.gz'
            with tarfile.open(good,'w:gz') as archive:
                info=tarfile.TarInfo('etc/systemd/system/mgs-finance-dash.service');info.size=len(payload);archive.addfile(info,io.BytesIO(payload))
            self.assertEqual(mod.safe_tar(good),['etc/systemd/system/mgs-finance-dash.service'])
            bad=Path(raw)/'bad.tar.gz'
            with tarfile.open(bad,'w:gz') as archive:
                info=tarfile.TarInfo('../escape');info.size=len(payload);archive.addfile(info,io.BytesIO(payload))
            with self.assertRaises(RuntimeError):
                mod.safe_tar(bad)


if __name__ == '__main__':
    unittest.main()

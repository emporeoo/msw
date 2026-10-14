"""Recovery scheduling checks using temporary inputs, without executing game code."""

import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest.mock import patch
import unittest

from msw_batch import cached_success, isolated_worker, run_jobs, validate_paths, write_json

ROOT = Path(__file__).resolve().parents[1]


class BatchTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(dir=ROOT / 'dump/script-decoder')
        self.directory = Path(self.temporary.name)
        self.inputs = self.directory / 'inputs'
        self.output = self.directory / 'outputs'
        self.inputs.mkdir()
        self.output.mkdir()
        self.first = self.inputs / 'first.bin'
        self.second = self.inputs / 'second.bin'
        self.first.write_bytes(b'original')
        self.second.write_bytes(b'other')

    def tearDown(self):
        self.temporary.cleanup()

    def cache(self):
        folder = self.output / self.first.stem
        folder.mkdir()
        source = folder / 'module.py'
        source.write_text('value = 1\n', encoding='utf8')
        bytecode = folder / 'normalized.pyc'
        bytecode.write_bytes(b'normalized bytecode fixture')
        row = dict(input=str(self.first.resolve()), source=str(source.resolve()), input_stage='auto',
                   decoder_fingerprint='version', fully_recovered=True, source_validated=True,
                   stages={'grammar': 'pass'}, sha256=hashlib.sha256(self.first.read_bytes()).hexdigest(),
                   source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
                   pyc=str(bytecode.resolve()), pyc_sha256=hashlib.sha256(bytecode.read_bytes()).hexdigest())
        write_json(folder / 'result.json', row)
        return source

    def test_resume_requires_matching_input_source_and_decoder(self):
        source = self.cache()
        self.assertTrue(cached_success(self.first, self.output, 'auto', 'version')['skipped'])
        self.assertIsNone(cached_success(self.first, self.output, 'auto', 'changed'))
        self.assertIsNone(cached_success(self.first, self.output, 'nxs', 'version'))
        source.write_text('changed\n', encoding='utf8')
        self.assertIsNone(cached_success(self.first, self.output, 'auto', 'version'))

    def test_changed_input_and_missing_artifact_are_retried(self):
        source = self.cache()
        self.first.write_bytes(b'changed')
        self.assertIsNone(cached_success(self.first, self.output, 'auto', 'version'))
        self.first.write_bytes(b'original')
        source.unlink()
        self.assertIsNone(cached_success(self.first, self.output, 'auto', 'version'))

    def test_failed_or_corrupt_cache_is_retried(self):
        self.cache()
        result_file = self.output / self.first.stem / 'result.json'
        row = json.loads(result_file.read_text())
        row['fully_recovered'] = False
        write_json(result_file, row)
        self.assertIsNone(cached_success(self.first, self.output, 'auto', 'version'))
        result_file.write_text('{')
        self.assertIsNone(cached_success(self.first, self.output, 'auto', 'version'))

    def test_changed_or_missing_pyc_is_retried(self):
        self.cache()
        bytecode = self.output / self.first.stem / 'normalized.pyc'
        bytecode.write_bytes(b'changed')
        self.assertIsNone(cached_success(self.first, self.output, 'auto', 'version'))
        bytecode.unlink()
        self.assertIsNone(cached_success(self.first, self.output, 'auto', 'version'))

    def test_requested_intermediates_must_exist_before_skip(self):
        self.cache()
        self.assertIsNone(cached_success(self.first, self.output, 'auto', 'version', keep=True))

    def test_output_cannot_be_inside_or_around_source_directory(self):
        for output in (self.inputs, self.inputs / 'generated', self.directory, self.first):
            with self.assertRaises(ValueError): validate_paths([self.first], output)
        self.assertEqual(validate_paths([self.first], self.output), self.output.resolve())

    def test_duplicate_stems_are_rejected(self):
        with self.assertRaises(ValueError): validate_paths([self.first, self.inputs / 'first.nxs'], self.output)

    def test_one_failure_does_not_stop_later_files(self):
        failed = dict(input=str(self.first), fully_recovered=False, failure_stage='normalize', error='unmapped', stages={})
        good = dict(input=str(self.second), fully_recovered=True, stages={})
        with patch('msw_batch.fingerprint', return_value='version'), patch('msw_script_decoder.process',
                side_effect=[failed, good]) as decoder, patch('sys.stdout', new_callable=io.StringIO):
            rows = run_jobs([self.first, self.second], self.output)
        self.assertEqual(decoder.call_count, 2)
        self.assertEqual([r['fully_recovered'] for r in rows], [False, True])
        self.assertEqual(len(json.loads((self.output / 'report.json').read_text())), 2)
        self.assertEqual(self.first.read_bytes(), b'original')

    def test_worker_timeout_retains_completed_stages(self):
        folder = self.output / self.first.stem
        def timeout(*args, **kwargs):
            folder.mkdir()
            write_json(folder / 'result.json', dict(input=str(self.first), success=True, fully_recovered=False,
                       source_validated=False, stages={'marshal': 'pass', 'normalize': 'pass', 'decompile': 'not_run'}))
            raise subprocess.TimeoutExpired(args[0], 1)
        with patch('msw_batch.subprocess.run', side_effect=timeout):
            row, _ = isolated_worker(self.first, self.output, 'auto', False, 1)
        self.assertEqual(row['error_type'], 'TimeoutError')
        self.assertEqual(row['stages']['normalize'], 'pass')
        self.assertEqual(row['stages']['decompile'], 'fail')
        self.assertFalse(row['fully_recovered'])

    def test_cli_requires_explicit_output_and_batch_flag(self):
        cli = str(ROOT / 'tools/msw_script_decoder.py')
        missing_output = subprocess.run([sys.executable, cli, '--batch', str(self.first)],
                                        capture_output=True, text=True)
        self.assertEqual(missing_output.returncode, 2)
        self.assertIn('--out', missing_output.stderr)
        manifest = self.directory / 'manifest.json'
        write_json(manifest, [str(self.first)] * 301)
        too_many = subprocess.run([sys.executable, cli, '--manifest', str(manifest),
                                   '--out', str(self.output)], capture_output=True, text=True)
        self.assertEqual(too_many.returncode, 2)
        self.assertIn('requires explicit --batch', too_many.stderr)
        implicit_directory = subprocess.run([sys.executable, cli, '--batch-dir', str(self.inputs),
                                             '--out', str(self.output)], capture_output=True, text=True)
        self.assertEqual(implicit_directory.returncode, 2)
        self.assertIn('--batch-dir requires --batch', implicit_directory.stderr)

    def test_worker_crash_is_recorded(self):
        with patch('msw_batch.subprocess.run', return_value=subprocess.CompletedProcess([], 1, '', 'worker crashed')):
            row, _ = isolated_worker(self.first, self.output, 'auto', False, 1)
        self.assertEqual(row['error_type'], 'WorkerError')
        self.assertIn('worker crashed', row['error'])


if __name__ == '__main__':
    unittest.main()

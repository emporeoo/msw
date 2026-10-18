"""7G-2B closure guards: redacted publication pin and no unredacted-proposal reads."""
import importlib.util
import json
import os
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[3]
PHASE = ROOT / 'analysis/phase7g2b-economy-leveling'
PROPOSAL = 'analysis/phase7g2b-economy-leveling/supersession_proposal.md'


def runner():
    spec = importlib.util.spec_from_file_location('closure_runner_test', PHASE / 'run_tests_closure.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class RedactionPinTests(unittest.TestCase):
    def setUp(self):
        self.runner = runner()
        parent = PHASE / 'private/closure'
        parent.mkdir(parents=True, exist_ok=True)
        self.temp = TemporaryDirectory(dir=parent)
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        for name in (PROPOSAL, 'analysis/phase7g2b-economy-leveling/closure/redaction_record.json'):
            target = self.root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, target)

    def test_published_proposal_is_the_pinned_redaction(self):
        record = self.runner.check_redaction(self.root)
        self.assertNotEqual(record['redacted_sha256'], record['original_sha256'])
        entry = json.loads((PHASE / 'continuation/entry_hashes.json').read_text())
        self.assertEqual(entry[PROPOSAL], record['original_sha256'])

    def test_any_published_proposal_change_is_rejected(self):
        path = self.root / PROPOSAL
        path.write_bytes(path.read_bytes() + b'\n')
        with self.assertRaisesRegex(ValueError, 'published proposal is not the pinned redaction'):
            self.runner.check_redaction(self.root)

    def test_redaction_record_change_is_rejected(self):
        path = self.root / 'analysis/phase7g2b-economy-leveling/closure/redaction_record.json'
        path.write_text(path.read_text().replace('"private_original_git_ignored": true',
                                                 '"private_original_git_ignored": false'))
        with self.assertRaisesRegex(ValueError, 'pinned record changed'):
            self.runner.check_redaction(self.root)

    def test_entry_snapshot_exemption_is_only_the_redacted_proposal(self):
        self.assertEqual(self.runner.ENTRY_EXEMPT, frozenset((PROPOSAL,)))


class ForbiddenReadTests(unittest.TestCase):
    def test_unredacted_copies_cannot_be_opened_and_other_reads_are_recorded(self):
        module = runner()
        opened = set()
        hook = module.read_guard(opened)
        for path in module.FORBIDDEN:
            with self.assertRaisesRegex(PermissionError, 'unredacted proposal'):
                hook('open', (path, 'rb', 0))
        allowed = os.fspath(ROOT / PROPOSAL)
        hook('open', (allowed, 'rb', 0))
        hook('open', (3, 'rb', 0))
        hook('exec', (allowed,))
        self.assertIn(module.normal(allowed), opened)
        self.assertFalse(any(module.normal(path) in opened for path in module.FORBIDDEN))


if __name__ == '__main__':
    unittest.main()

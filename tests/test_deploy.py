"""Protect the traffic switch: failed preview must never promote."""
import importlib.util
import json
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('rollout', 'scripts/deploy.py')
rollout = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rollout)


class PromotionTests(unittest.TestCase):
    def exercise(self, check_effect=None):
        commands = []
        def fake_run(*args, capture=False):
            if capture:
                return json.dumps({'blueGreen': {'activeSlot': 'blue', 'images': {'blue': 'old', 'green': 'older'}}})
            commands.append(args)
        with patch.object(rollout, 'run', side_effect=fake_run), patch.object(rollout, 'check', side_effect=check_effect) as checks, patch('sys.argv', ['deploy.py', '--namespace', 'dev', '--image-tag', 'new', '--base-url', 'http://example.test']):
            try:
                rollout.main()
            except RuntimeError:
                pass
        return commands, checks

    def test_success_checks_preview_before_live(self):
        commands, checks = self.exercise()
        self.assertEqual([c[-1] for c in commands], ['blueGreen.activeSlot=blue', 'blueGreen.activeSlot=green'])
        self.assertEqual(checks.call_args_list[0].args[0], 'http://example.test/dev/preview/')
        self.assertEqual(checks.call_args_list[1].args[0], 'http://example.test/dev/')

    def test_failed_preview_preserves_live(self):
        commands, _ = self.exercise(RuntimeError('preview unhealthy'))
        self.assertEqual([c[-1] for c in commands], ['blueGreen.activeSlot=blue'])

    def test_failed_live_restores_previous_slot(self):
        commands, _ = self.exercise([None, RuntimeError('live unhealthy')])
        self.assertEqual([c[-1] for c in commands], ['blueGreen.activeSlot=blue', 'blueGreen.activeSlot=green', 'blueGreen.activeSlot=blue'])


if __name__ == '__main__':
    unittest.main()

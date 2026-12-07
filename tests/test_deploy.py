"""Protect the traffic switch: failed preview must never promote."""
# Import importlib.util to load the rollout script as a module for isolated tests.
import importlib.util
# Import json to convert Python objects to and from JSON.
import json
# Import unittest to define automated tests and assertions.
import unittest
# Import unittest.mock to replace real AWS or deployment calls with safe test doubles.
from unittest.mock import patch

# Locate the rollout script to load it for unit testing without running its main entry point.
spec = importlib.util.spec_from_file_location('rollout', 'scripts/deploy.py')
# Create a module object from the rollout script specification.
rollout = importlib.util.module_from_spec(spec)
# Load the rollout functions so their CLI calls can be patched safely.
spec.loader.exec_module(rollout)


# Test blue-green traffic safety with all infrastructure operations mocked.
class PromotionTests(unittest.TestCase):
    # Run one simulated rollout and return recorded Helm commands and HTTP-check calls.
    def exercise(self, check_effect=None):
        # Record simulated Helm commands for later order/rollback assertions.
        commands = []
        # Replace real Helm execution with recorded commands so tests cannot deploy anything.
        def fake_run(*args, capture=False):
            # Return fake existing Helm values when the rollout asks for the current release.
            if capture:
                # Pretend blue is live with old images, so the candidate must be green.
                return json.dumps({'blueGreen': {'activeSlot': 'blue', 'images': {'blue': 'old', 'green': 'older'}}})
            # Record a proposed Helm command instead of executing it.
            commands.append(args)
        # Patch deployment commands, public checks and CLI arguments to keep the entire rollout test
        # offline.
        with patch.object(rollout, 'run', side_effect=fake_run), patch.object(rollout, 'check', side_effect=check_effect) as checks, patch('sys.argv', ['deploy.py', '--namespace', 'dev', '--image-tag', 'new', '--base-url', 'http://example.test']):
            # Run this operation with the validation, cleanup or rollback handlers below.
            try:
                # Exercise the real rollout decision logic with the patched dependencies.
                rollout.main()
            except RuntimeError:
                # Ignore the expected simulated rollout error so the test can inspect rollback commands.
                pass
        # Return the recorded command order and mocked checks to the individual test.
        return commands, checks

    # Ensure preview is checked before promotion and the live route is checked afterward.
    def test_success_checks_preview_before_live(self):
        # Run a successful simulated rollout and inspect both commands and HTTP-check order.
        commands, checks = self.exercise()
        # Check the expected result: assertEqual([c[-1] for c in commands], ['blueGreen.activeSlot=blue',
        # 'blueGreen.activeSlot=green']).
        self.assertEqual([c[-1] for c in commands], ['blueGreen.activeSlot=blue', 'blueGreen.activeSlot=green'])
        # Check the expected result: assertEqual(checks.call_args_list[0].args[0],
        # 'http://example.test/dev/preview/').
        self.assertEqual(checks.call_args_list[0].args[0], 'http://example.test/dev/preview/')
        # Check the expected result: assertEqual(checks.call_args_list[1].args[0],
        # 'http://example.test/dev/').
        self.assertEqual(checks.call_args_list[1].args[0], 'http://example.test/dev/')

    # Ensure a bad preview never changes the live Service selector.
    def test_failed_preview_preserves_live(self):
        # Simulate the requested failure and inspect which live-slot changes were attempted.
        commands, _ = self.exercise(RuntimeError('preview unhealthy'))
        # Check the expected result: assertEqual([c[-1] for c in commands],
        # ['blueGreen.activeSlot=blue']).
        self.assertEqual([c[-1] for c in commands], ['blueGreen.activeSlot=blue'])

    # Ensure a post-promotion failure restores the previous live colour.
    def test_failed_live_restores_previous_slot(self):
        # Simulate the requested failure and inspect which live-slot changes were attempted.
        commands, _ = self.exercise([None, RuntimeError('live unhealthy')])
        # Check the expected result: assertEqual([c[-1] for c in commands], ['blueGreen.activeSlot=blue',
        # 'blueGreen.activeSlot=green', 'blueGreen.activeSlot=blue']).
        self.assertEqual([c[-1] for c in commands], ['blueGreen.activeSlot=blue', 'blueGreen.activeSlot=green', 'blueGreen.activeSlot=blue'])


# Run the entry point only when executing this file, not when a test imports it.
if __name__ == '__main__':
    # Discover and run the test cases when this test file is executed directly.
    unittest.main()

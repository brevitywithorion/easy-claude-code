import importlib.util
import unittest
from pathlib import Path
from unittest.mock import Mock

spec = importlib.util.spec_from_file_location(
    "l5_state_commands",
    Path(__file__).resolve().parents[1] / "examples" / "l5_state_commands.py",
)
l5 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(l5)


class ModelSelectionTests(unittest.TestCase):
    def setUp(self):
        self.callback = Mock()
        self.store = l5.AppStateStore(l5.AppState(model="model-a"), on_change=self.callback)

    def test_reselecting_current_model_is_a_noop(self):
        l5.cmd_model(self.store, "model-b")
        self.assertEqual(self.callback.call_count, 1)
        state = self.store.get()
        history = list(self.store._history)

        for args in ("model-b", "  model-b  "):
            l5.cmd_model(self.store, args)
            self.assertIs(self.store.get(), state)
            self.assertEqual(self.store._history, history)
        self.assertEqual(self.callback.call_count, 1)

        self.assertTrue(self.store.undo())
        self.assertEqual(self.store.get().model, "model-a")

    def test_reselecting_initial_model_keeps_undo_unavailable(self):
        l5.cmd_model(self.store, "model-a")
        self.callback.assert_not_called()
        self.assertEqual(len(self.store._history), 1)
        self.assertFalse(self.store.undo())

    def test_switching_models_records_one_entry_each(self):
        l5.cmd_model(self.store, "model-b")
        l5.cmd_model(self.store, "模型-c")
        self.assertEqual(self.callback.call_count, 2)
        self.assertEqual(len(self.store._history), 3)
        self.assertEqual(self.store.get().model, "模型-c")
        self.assertTrue(self.store.undo())
        self.assertEqual(self.store.get().model, "model-b")

    def test_empty_or_whitespace_argument_reports_current_model(self):
        state = self.store.get()
        for args in ("", "   ", "\t\n"):
            result = l5.cmd_model(self.store, args)
            self.assertIn("model-a", result)
            self.assertIs(self.store.get(), state)
        self.callback.assert_not_called()
        self.assertEqual(len(self.store._history), 1)

    def test_model_command_through_input_handler(self):
        l5.handle_input("/model model-b", self.store)
        l5.handle_input("/model model-b", self.store)
        self.assertEqual(self.callback.call_count, 1)
        self.assertTrue(self.store.undo())
        self.assertEqual(self.store.get().model, "model-a")


if __name__ == "__main__":
    unittest.main()

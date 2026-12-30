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


class CompactTests(unittest.TestCase):
    def setUp(self):
        self.callback = Mock()
        self.store = l5.AppStateStore(
            l5.AppState(cost_usd=0.01), on_change=self.callback
        )

    def assert_empty_compaction_is_noop(self):
        state = self.store.get()
        history = list(self.store._history)
        self.callback.reset_mock()
        for _ in range(2):
            result = l5.handle_input("/compact", self.store)
            self.assertTrue(result)
            self.assertIs(self.store.get(), state)
            self.assertEqual(self.store.get().messages, ())
            self.assertEqual(self.store.get().cost_usd, state.cost_usd)
            self.assertEqual(self.store._history, history)
            self.callback.assert_not_called()

    def test_initial_empty_session(self):
        self.assert_empty_compaction_is_noop()
        self.assertFalse(self.store.undo())

    def test_cleared_session_preserves_undo_history(self):
        l5.add_message(self.store, "user", "你好")
        l5.handle_input("/clear", self.store)
        self.assert_empty_compaction_is_noop()
        self.assertTrue(self.store.undo())
        self.assertEqual(
            self.store.get().messages, ({"role": "user", "content": "你好"},)
        )

    def test_nonempty_session_still_compacts(self):
        l5.add_message(self.store, "user", "first")
        l5.add_message(self.store, "assistant", "second")
        before = self.store.get()
        self.callback.reset_mock()

        result = l5.handle_input("/compact", self.store)

        self.assertEqual(result, "已将 2 条消息压缩为摘要")
        self.assertEqual(
            self.store.get().messages,
            ({"role": "system", "content": "[已压缩 2 条历史消息]"},),
        )
        self.assertEqual(self.store.get().cost_usd, before.cost_usd)
        self.callback.assert_called_once_with(before, self.store.get())
        self.assertTrue(self.store.undo())
        self.assertIs(self.store.get(), before)


if __name__ == "__main__":
    unittest.main()

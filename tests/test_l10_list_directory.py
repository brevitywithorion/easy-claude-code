import importlib.util
import unittest
from pathlib import Path
from unittest import mock

spec = importlib.util.spec_from_file_location(
    "l10_mcp",
    Path(__file__).resolve().parents[1] / "examples" / "l10_mcp.py",
)
l10 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(l10)


def list_directory(entries, dirs=()):
    server = l10.MockMCPServer()
    dir_paths = {f"/synthetic/{name}" for name in dirs}
    with mock.patch("os.listdir", return_value=list(entries)) as listdir, \
            mock.patch("os.path.isdir", side_effect=lambda p: p in dir_paths):
        result = server._execute("list_directory", {"path": "/synthetic"})
    listdir.assert_called_once_with("/synthetic")
    return result


class ListDirectoryOmittedTests(unittest.TestCase):
    def names(self, count):
        return [f"file{i:02d}.txt" for i in range(count)]

    def test_empty_directory_message_is_unchanged(self):
        self.assertEqual(list_directory([]), "(空目录)")

    def test_up_to_twenty_entries_have_no_omission_note(self):
        for count in (19, 20):
            lines = list_directory(reversed(self.names(count))).splitlines()
            self.assertEqual(lines, [f"  {name}" for name in self.names(count)])

    def test_more_than_twenty_entries_report_omitted_count(self):
        for count in (21, 45):
            lines = list_directory(reversed(self.names(count))).splitlines()
            self.assertEqual(lines[:20], [f"  {name}" for name in self.names(20)])
            self.assertEqual(len(lines), 21)
            self.assertIn(f"另有 {count - 20} 项未显示", lines[20])
            self.assertIn("20", lines[20])

    def test_directory_markers_are_preserved(self):
        names = self.names(21)
        result = list_directory(names, dirs={names[0], names[20]})
        lines = result.splitlines()
        self.assertEqual(lines[0], f"  {names[0]}/")
        self.assertNotIn(f"{names[20]}/", result)
        self.assertIn("另有 1 项未显示", lines[-1])


if __name__ == "__main__":
    unittest.main()

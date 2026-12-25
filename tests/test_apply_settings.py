import pathlib
import sys
import tempfile
import unittest
import uuid
import winreg

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "src"))
import apply_settings as s  # noqa: E402

class Settings(unittest.TestCase):
    def test_apply_twice_then_undo_restores_original(self):
        path = "Software\\PotPlayerHelperTest-" + uuid.uuid4().hex
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, path) as k, tempfile.TemporaryDirectory() as d:
            try:
                b = pathlib.Path(d) / "b.json"
                winreg.SetValueEx(k, "MessageVisible", 0, winreg.REG_DWORD, 1)
                winreg.SetValueEx(k, "AudioVolume", 0, winreg.REG_DWORD, 67)
                s.apply(path, b); s.apply(path, b)
                self.assertEqual((s.read(k, "BookmarkSaveExternal"), s.read(k, "MessageVisible")), (1, 0))
                s.undo(path, b)
                self.assertEqual((s.read(k, "BookmarkSaveExternal"), s.read(k, "MessageVisible")), (None, 1))
                self.assertEqual(s.read(k, "AudioVolume"), 67)
                self.assertFalse(b.exists())
            finally:
                winreg.DeleteKey(winreg.HKEY_CURRENT_USER, path)

if __name__ == "__main__":
    unittest.main()

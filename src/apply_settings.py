"""Apply your PotPlayer settings. Use --undo to put the previous values back."""
import argparse
import json
import pathlib
import subprocess
import sys
import winreg

KEY = r"Software\DAUM\PotPlayerMini64\Settings"
BACKUP = pathlib.Path(__file__).resolve().parent.parent / "settings_backup.json"
SETTINGS = [
    ("BookmarkSaveExternal", 1, "Save bookmarks in .pbf files next to the video"),
    ("MessageVisible", 0, "Hide the 'Playback paused / resumed' messages"),
]


def potplayer_running():
    out = subprocess.run(["tasklist", "/FO", "CSV", "/NH"], capture_output=True, text=True, errors="replace",
                         creationflags=subprocess.CREATE_NO_WINDOW).stdout.lower()
    return "potplayermini64.exe" in out or "potplayer64.exe" in out


def read(key, name):
    try:
        return winreg.QueryValueEx(key, name)[0]
    except FileNotFoundError:
        return None  # not set: PotPlayer uses its own default


def write(key, name, value):
    if value is None:
        try:
            winreg.DeleteValue(key, name)
        except FileNotFoundError:
            pass
    else:
        winreg.SetValueEx(key, name, 0, winreg.REG_DWORD, value)


def apply(key_path=KEY, backup=BACKUP):
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_READ | winreg.KEY_WRITE) as key:
        if not backup.exists():  # keep the oldest values, so undo returns to how it was at first
            backup.write_text(json.dumps({name: read(key, name) for name, _, _ in SETTINGS}), encoding="utf-8")
        for name, value, label in SETTINGS:
            already = read(key, name) == value
            write(key, name, value)
            if read(key, name) != value:
                sys.exit(f"Could not save: {label}")
            print(f"  {'Already on' if already else 'Applied   '}  {label}")


def undo(key_path=KEY, backup=BACKUP):
    if not backup.exists():
        sys.exit("Nothing to undo.")
    old = json.loads(backup.read_text(encoding="utf-8"))
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_READ | winreg.KEY_WRITE) as key:
        for name, _, label in SETTINGS:
            write(key, name, old.get(name))
            print(f"  Restored    {label}")
    backup.unlink()


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--undo", action="store_true")
    args = ap.parse_args()
    if potplayer_running():
        # PotPlayer saves its own settings when it closes, which would replace these
        sys.exit("PotPlayer is open. Close it, then click again.")
    try:
        undo() if args.undo else apply()
    except FileNotFoundError:
        sys.exit("PotPlayer's settings were not found. Open and close PotPlayer once, then try again.")
    print("Done. The change shows the next time you open PotPlayer.")


if __name__ == "__main__":
    main()

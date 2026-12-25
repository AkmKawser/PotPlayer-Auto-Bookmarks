"""Turn off A-B repeat and apply your PotPlayer settings. Use --undo to put the previous settings back."""
import argparse
import ctypes
import json
import pathlib
import subprocess
import sys
import time
import winreg
from ctypes import wintypes

KEY = r"Software\DAUM\PotPlayerMini64\Settings"
BACKUP = pathlib.Path(__file__).resolve().parent.parent / "settings_backup.json"
WINDOW_CLASS = "PotPlayer64"
WM_COMMAND = 0x0111
AB_REPEAT_RESET = 10253
SETTINGS = [
    ("BookmarkSaveExternal", 1, "Store bookmarks into .pbf files"),
    ("BookmarkUseThumbnail", 1, "View bookmarks as thumbnails"),
    ("BookmarkPromptAdd", 1, "Prompt before adding a bookmark"),
    ("BookmarkShowList", 1, "Show the bookmark list in the menu"),
    ("BookmarkAutoDelete", 0, "Do not auto delete the selected bookmarks"),
    ("MessageVisible", 0, "Hide the 'Playback paused / resumed' messages"),
]


def potplayer_running():
    out = subprocess.run(["tasklist", "/FO", "CSV", "/NH"], capture_output=True, text=True, errors="replace",
                         creationflags=subprocess.CREATE_NO_WINDOW).stdout.lower()
    return "potplayermini64.exe" in out or "potplayer64.exe" in out


def clear_ab_repeat():
    """Press PotPlayer's own "undo A-B" command in every open window. Returns how many windows."""
    user32 = ctypes.WinDLL("user32")
    windows = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def check(window, _):
        name = ctypes.create_unicode_buffer(64)
        user32.GetClassNameW(window, name, 64)
        if name.value == WINDOW_CLASS:
            windows.append(window)
        return True

    user32.EnumWindows(check, 0)
    for window in windows:
        user32.PostMessageW(wintypes.HWND(window), WM_COMMAND, AB_REPEAT_RESET, 0)
    return len(windows)


def wait_until_closed():
    # PotPlayer saves its own settings when it closes, which would replace these
    print("Close PotPlayer to finish. Waiting...", flush=True)
    while potplayer_running():
        time.sleep(1)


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
        # keep the oldest values, so undo returns to how it was at first
        old = json.loads(backup.read_text(encoding="utf-8")) if backup.exists() else {}
        old = {name: read(key, name) for name, _, _ in SETTINGS} | old
        backup.write_text(json.dumps(old), encoding="utf-8")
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
            if name in old:
                write(key, name, old[name])
                print(f"  Restored    {label}")
    backup.unlink()


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--undo", action="store_true")
    args = ap.parse_args()
    if args.undo and not BACKUP.exists():
        sys.exit("Nothing to undo.")
    if potplayer_running():
        if not args.undo and clear_ab_repeat():
            print("  Turned off  A-B repeat")
        wait_until_closed()
    elif not args.undo:
        print("  Already off A-B repeat (it ends when PotPlayer closes)")
    try:
        undo() if args.undo else apply()
    except FileNotFoundError:
        sys.exit("PotPlayer's settings were not found. Open and close PotPlayer once, then try again.")
    print("Done. The change shows the next time you open PotPlayer.")


if __name__ == "__main__":
    main()

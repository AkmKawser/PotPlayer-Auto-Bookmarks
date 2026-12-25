# PotPlayer Auto Bookmarks

Adds topic bookmarks to every video in a folder, so you can jump straight to the part you want in [PotPlayer](https://potplayer.tv/).

It listens to the video, works out where each new topic starts, names it in English, and saves a `.pbf` bookmark file next to the video. **It runs on your own PC, with no subscription, API key or usage cost.**

![The PotPlayer Helper window, bookmarking a folder of videos](docs/images/window.png)

## Example

Bookmarks made from a 22-minute networking class taught in Bangla, with no subtitles or chapters:

| Time | Bookmark |
|---|---|
| 00:02 | Introduction to Computing Networks |
| 03:32 | Private and Public Networks |
| 09:45 | Client-Server and Peer-to-Peer |
| 13:26 | Star Network Topology |
| 14:50 | Ring Network Topology |
| 18:33 | Mesh Topology Overview |

These are 6 of the 15 it made, in about 1.5 minutes on an RTX 2060 (12 GB).

## Features

- Bookmarks a whole folder, including subfolders, or only the videos you select. Every video has its own progress bar.
- Uses existing chapters when a video has them.
- Never changes a video or overwrites an existing `.pbf` file.
- Can be stopped and continued later; finished videos are skipped.
- Skips damaged or silent files, says why, and carries on.
- Turns off A-B repeat and applies useful PotPlayer settings with one click. The settings can be undone.

## What you need

- Windows 10 or 11, and PotPlayer (64-bit)
- An NVIDIA graphics card. It was built and tested on one with 12 GB of memory; smaller cards are untested
- About 15 GB of free disk space
- [ffmpeg](https://ffmpeg.org/), [Ollama](https://ollama.com/) and [uv](https://docs.astral.sh/uv/):

```powershell
winget install Gyan.FFmpeg
```

```powershell
winget install Ollama.Ollama
```

```powershell
winget install astral-sh.uv
```

## Install

1. Download this project (**Code > Download ZIP**) and extract it where you want to keep it.
2. Double-click **`Install.bat`**. It downloads about 12 GB, most of it AI models.
3. Double-click **`PotPlayer Helper.bat`**.

If you move the folder later, run `Install.bat` again. It won't download the models twice.

## Use

### Add bookmarks

1. Click **Folder...** to choose a folder, or **Videos...** to select one or more videos (hold **Ctrl** or **Shift** to select several).
2. Leave the language on **Detect automatically**, or choose it if detection gets it wrong.
3. Click **Add bookmarks**.
4. Open a video in PotPlayer and press **H** to see its bookmarks.

To redo a video, delete its `.pbf` file and run it again.

### Apply PotPlayer settings

Click **Apply settings**. If PotPlayer is open, A-B repeat is turned off right away, and the rest is applied when you close PotPlayer. **Undo** restores the previous settings.

| Setting | Effect |
|---|---|
| Turn off A-B repeat | Clears the A and B points, so the video stops looping one section |
| Store bookmarks into `.pbf` files | Bookmarks you add yourself are stored next to the video, not in the Windows registry |
| View bookmarks as thumbnails | Shows a picture beside each bookmark |
| Prompt before adding a bookmark | Lets you type a name when you press **P** |
| Show the bookmark list in the menu | Lists the bookmarks in the **H** menu |
| Do not auto delete the selected bookmarks | Keeps a bookmark after you use it |
| Hide general messages | Removes the "Playback paused / resumed" text |

### Command line

```powershell
.venv\Scripts\python.exe src\auto_bookmarks.py "D:\Videos" --lang bn
```

```powershell
.venv\Scripts\python.exe src\apply_settings.py --undo
```

## How it works

![Flow: chapters are used directly; otherwise speech becomes text, a local AI finds topics, and the result is tidied into a bookmark file](docs/images/how-it-works.png)

More detail is in [How it works](docs/how-it-works.md). For problems, see [Troubleshooting](docs/troubleshooting.md).

## Limits

- Topic breaks and titles are an AI's best guess. Structured lessons work better than casual talk.
- Tested with Bangla and Hindi speech, on a few videos. Whisper supports English and many other languages, but they haven't been tested here.
- Videos with little speech, such as gameplay or music, are skipped.
- It doesn't download videos.

## Project structure

| Path | Contents |
|---|---|
| `PotPlayer Helper.bat` | Starts the program |
| `Install.bat`, `scripts/` | Installer |
| `src/app.pyw` | The window |
| `src/auto_bookmarks.py` | Finds topics and writes bookmarks |
| `src/apply_settings.py` | Applies and undoes PotPlayer settings |
| `tests/` | Automated tests |
| `docs/` | Documentation and images |
| `chat/chatLog.md` | How the project was planned and built |

Run the tests with:

```powershell
.venv\Scripts\python.exe -m unittest discover -s tests
```

This is an independent project, not connected to PotPlayer or Kakao.

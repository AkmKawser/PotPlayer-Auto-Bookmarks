# How it works

![Flow from video to bookmark file](images/how-it-works.png)

## 1. Look for existing chapters

The program uses the first of these it finds:

1. Chapters inside the video file.
2. YouTube chapters in a yt-dlp `.info.json` file next to the video.
3. Timestamps in that file's description, such as `05:20 Load balancer`. There must be at least three, in order, starting at 0:00.

Chapter lists with no real names ("Chapter 1, Chapter 2") are ignored.

## 2. Turn speech into text

Whisper `large-v3` translates the speech to English, with a time for each line. Translating worked better than writing down the original language: in testing, the Bangla text was badly misspelled, while the English was clear enough to find topics.

Long videos are read in 30-minute pieces to limit memory use. Finished transcripts are saved in `cache/`, so an interrupted run doesn't repeat this step.

## 3. Find the topics

A local model (`gemma4:12b`, run by Ollama) reads the numbered lines and returns the line where each topic starts, plus a short title. It chooses line numbers rather than times, so it can't invent a time. Long transcripts are read in parts, and each part is told what the previous topic was. If the model fails, for example because another program is using the graphics card, the program waits and tries twice more.

## 4. Tidy up

- Line numbers that don't exist are dropped.
- Repeated titles are merged.
- A topic shorter than the minimum gap is dropped in favor of the one after it. The opening bookmark always stays.

| Video length | Minimum gap |
|---|---|
| Under 45 minutes | 25 seconds |
| 45 minutes to 2 hours | 1 minute |
| Over 2 hours | 2 minutes |

## 5. Save the bookmark file

The file has the video's name with the ending `.pbf`. It is UTF-16 text, with times in milliseconds:

```ini
[Bookmark]
0=2060*Introduction to Computing Networks*
1=78380*Definition of Computer Networking*
2=
```

The file is written completely under a temporary name and then renamed. The rename fails if a `.pbf` already exists, so your own bookmarks can't be replaced.

## PotPlayer settings

These are stored in the registry under `HKEY_CURRENT_USER\Software\DAUM\PotPlayerMini64\Settings`:

| Name | Value | Effect |
|---|---|---|
| `BookmarkSaveExternal` | 1 | Store bookmarks into `.pbf` files |
| `BookmarkUseThumbnail` | 1 | View bookmarks as thumbnails |
| `BookmarkPromptAdd` | 1 | Prompt before adding a bookmark |
| `BookmarkShowList` | 1 | Show the bookmark list in the menu |
| `BookmarkAutoDelete` | 0 | Do not auto delete the selected bookmarks |
| `MessageVisible` | 0 | Hide general messages |

PotPlayer rewrites its settings when it closes, so the program waits for it to close before changing them. The previous values are kept in `settings_backup.json` for **Undo**.

A-B repeat is not a saved setting: it lasts until the points are cleared or PotPlayer closes. For each open PotPlayer window, the program sends PotPlayer's own "undo A-B" command (`WM_COMMAND` 10253). Setting new A and B points later turns it on again.

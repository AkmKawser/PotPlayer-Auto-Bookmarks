# Chat log

How this project was planned and built. Requests were made in Bangla and English; they are summarized here in English. Private details are left out.

## Session 1: 2026-12-26

### 1. The idea

**User:** PotPlayer can store bookmarks in a video. Can a script add them automatically to every video in a folder, at the points where a new topic starts? Is it possible without AI?

**Assistant:** Yes. PotPlayer reads bookmarks from a `.pbf` text file with the video's name. Without AI, the timing is rough and the titles are weak, so local AI models are a better fit.

### 2. The algorithm

**User:** How will the script know where a topic starts? What is the guess based on?

**Assistant:** It works from timed speech, not from the picture. The strongest clue is a change in meaning; phrases such as "now let's talk about" also help.

### 3. No subtitles

**User:** The videos have no subtitles. They may be in Bangla or Hindi, downloaded from YouTube.

**Assistant:** Use chapters when they exist, and Whisper on the PC when they don't.

### 4. No cost

**User:** It must not use tokens from any paid subscription.

**Assistant:** Everything will run locally with free tools. The cloud AI option was dropped.

### 5. First test

**User:** Go ahead.

**Result:** a 22-minute Bangla class got 12 bookmarks, and PotPlayer showed the markers. The Hindi test couldn't run because YouTube blocked the download.

| Found in the test | Decision |
|---|---|
| Whisper's Bangla text was badly misspelled | Translate straight to English |
| YouTube's automatic captions had the wrong language | Don't use them |
| Real topics can be about 30 seconds apart | Shorten the minimum gap |

### 6. The full program

**User:** Build it.

**Result:** the folder version. In the first run, a short "Disadvantages of Bus Topology" entry pushed out "Mesh Topology". The rule was changed so that the short topic gives way to the next one. The same class then got 15 correct bookmarks.

### 7. PotPlayer settings and a window

**User:** Also apply my PotPlayer settings with a click, as a separate script. Put everything in one graphical window with buttons.

**Result:** a window that runs two separate scripts. The settings were tested on a separate copy of PotPlayer.

| Setting | Outcome |
|---|---|
| Save bookmarks in `.pbf` files | Works, included |
| Hide "Playback paused / resumed" messages | Works, included |
| Turn off A-B repeat | No reliable setting found, left out |

### 8. Publishing

**User:** Publish it on GitHub as a public project, with proper documentation and folder structure, and keep a chat log.

**Result:** added an installer, documentation, a diagram and this log.

### 9. A-B repeat and bookmark options

**User:** Also turn off A-B repeat, and set the options shown in a screenshot of PotPlayer's bookmark menu, all with the same click.

**Result:** the first version looked for a saved setting that turns off A-B repeat, and there isn't one. The button now sends PotPlayer's own "undo A-B" command instead. In a test on a separate copy, all 4 players that were cleared stopped looping, and the 2 that weren't cleared kept looping.

Four bookmark options were added: thumbnails, prompt before adding, show the list in the menu, and no auto delete. If PotPlayer is open, the program waits for it to close and then applies the settings.

### 10. Selected videos

**User:** Also add a way to select one video, or several.

**Result:** the window now has two buttons, **Folder...** and **Videos...**. Selected videos that already have bookmarks are left alone.

A test failed while another run was using the graphics card, because the topic model couldn't start. The program now waits and tries twice more before it skips a video.

### 11. Clearer progress

**User:** Show the number and the percentage on the progress bars.

**Result:** both bars now show a large percentage and the video count from the start. The bar for all videos used to move only when a video finished; it now moves all the time. A list also shows every video with its own bar, percentage and result.

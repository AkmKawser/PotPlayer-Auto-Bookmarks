# Troubleshooting

| Problem | What to do |
|---|---|
| "Run Install.bat first" | Run `Install.bat`. |
| It stopped working after the folder was moved | Run `Install.bat` again. |
| "Ollama did not start" | Open the Ollama app, then try again. |
| "The AI model is missing" | Run `ollama pull gemma4:12b`. |
| "Close PotPlayer to finish. Waiting..." | Close every PotPlayer window. The settings are then applied by themselves. |
| Bookmarks don't appear | Check that the `.pbf` file is in the same folder as the video and has the same name. Then close and reopen the video. |
| Titles are about the wrong subject | The language may have been detected wrongly. Delete the `.pbf` file and the `cache` folder, choose the language, and run it again. |
| "Too little speech to find topics" | The video is mostly music, gameplay or silence, so there is nothing to work from. |
| "The topic AI failed 3 times", or out of memory errors | Close games and other programs that use the graphics card, and don't run two copies of this program at once. Then run it again: the speech part is saved. |
| A-B repeat is stuck on | Click **Apply settings** while PotPlayer is open, or press **Shift+[** and then **Shift+]** in PotPlayer. |

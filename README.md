# CountdownGallery

CountdownGallery is a PyQt6-based full-screen countdown timer built for presentations, events, and celebrations — like birthdays, parties, or any special occasion. Display it in full-screen mode over a photo slideshow with a large, bold countdown overlay so everyone in the room can see the seconds ticking away.

## Features

- **Full-screen countdown timer** — large, customisable text showing hours, minutes and seconds to your target date/time.
- **Photo slideshow** — loops through images in a chosen folder while the countdown runs.
- **Background image** — add a decorative background behind the slideshow.
- **Timer placement** — move the countdown anywhere on screen using keyboard shortcuts (`1`–`9` map to the 9-point grid).
- **Customisable appearance** — choose font family, size, colour, and spacing from a live config panel.
- **Synchronised audio** — load an MP3 and its playback position stays locked to the countdown so music ends exactly when the timer hits zero.
- **Auto video playback** — optionally specify a video file that plays automatically once the countdown completes.
- **Fullscreen toggle** — press `F` to enter fullscreen, `Esc` to exit.
- **One-click build** — packaged into a standalone `.exe` via PyInstaller, ready to distribute.

## Quick Start

1. Run the application to open the config panel.
2. Set your target **end time**.
3. Choose a **photo folder**, optional **background image**, and (optionally) an **audio file**.
4. Press **Fullscreen** to start the show.

Use the keyboard shortcuts shown on-screen to move the timer around and control the display.

## Building a Standalone Executable

```bash
pip install pyinstaller
pyinstaller --clean CountdownGallery.spec
```

The compiled executable will be placed in the `dist/` directory.

## License

MIT

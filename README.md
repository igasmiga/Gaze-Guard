<div align="center">

# 👀 GazeGuard

**Study in front of your webcam. Look away for too long and your future career starts to collapse, loudly.**

![Python](https://img.shields.io/badge/Python-3.11+-1b7446?logo=python&logoColor=white)
![MediaPipe](https://img.shields.io/badge/MediaPipe-Face%20Landmarker-4b9be0)
![Privacy](https://img.shields.io/badge/camera%20video-stays%20on%20your%20computer-d91f2b)

![Demo: focused studying, three alarm levels and the report](docs/demo.gif)

[🎬 Watch the video in better quality](docs/demo.mp4)

</div>

## What does it do?

GazeGuard uses your webcam to track where you are looking. Your screen and your paper notes count as
studying. Your phone, the wall and an empty chair do not. The longer you look away, the worse it gets
for your CV:

| Level 1: warning | Level 2: CV shrinking | Level 3: unemployed |
|:---:|:---:|:---:|
| ![Level 1](docs/level1.png) | ![Level 2](docs/level2.png) | ![Level 3](docs/level3.png) |
| Yellow background and the first memes | Everything turns grey, career frozen | A siren, breaking news and a pigeon with your job |

Look back at your work and the alarm stops.

## Features

- 🎯 **Calibrated to your eyes** in about 20 seconds, with optional support for paper notes
- ⏱️ **Three patience modes**: Normal (5, 15, 30 s), Strict (3, 8, 15 s) and Demo (2, 5, 9 s)
- 📈 **A career** that grows with your focus time, from hopeful applicant to Nobel Prize winner
- 🖼️ **Your own memes**, loaded from your computer
- 📊 **A session report** with a timeline, a list of alarms and CSV export
- 🧪 **An accuracy test** that shows how often the program is right

## Getting started

You need a webcam and Python 3.11 or newer. Tested on Windows 11 with Python 3.11.

```bash
git clone https://github.com/igasmiga/Gaze-Guard.git
cd Gaze-Guard/app
python -m pip install -r requirements.txt
python main.py
```

If the wrong camera turns on, run `python main.py --camera 1`.

## How to use it

| 1. Set up | 2. Calibrate |
|:---:|:---:|
| ![Start screen](docs/start.png) | ![Calibration](docs/calibration.png) |
| Enter your name, pick a mode and the alarm volume | Look at the dot and follow the instructions (Esc cancels) |
| **3. Study** | **4. Check the report** |
| ![Study session](docs/focus.png) | ![Report](docs/report.png) |
| The clock only counts focused time | See when you drifted off and for how long |

## How it works

1. **MediaPipe Face Landmarker** finds 478 points on your face, including your irises.
2. The program turns the position of your head and irises into a **gaze direction in degrees**.
3. Calibration sets a **screen zone and a notes zone**. Anything outside them counts as looking away.
4. A change has to last at least **0.6 s**, so blinking does not set off the alarm.

<details>
<summary><b>Project files</b></summary>

| File | What it does |
|---|---|
| `app/main.py` | starts the program |
| `app/app.py` | window, calibration, study session, report, accuracy test |
| `app/gaze.py` | turns face landmarks into a gaze direction |
| `app/attention.py` | tracks focus time and alarm levels |
| `app/camera.py` | webcam and face tracking |
| `app/sound.py` | beeps and the siren |
| `app/memes.py` | meme drawings and captions |
| `app/tests.py` | tests; run `python tests.py` in the `app` folder |
| `app/face_landmarker.task` | MediaPipe model; downloaded automatically if missing |

</details>

## Privacy

Video is processed only on your computer. The program never records or uploads it.

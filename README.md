# Quantum Mathematics Olympiad 2026 — Poster & Interactive Countdown Timer

Available as both a **one-click shareable Web App (GitHub Pages ready)** and a **Python (`PySide6`) Desktop App**, featuring the three-page workflow (**Organizer → Poster → Minimalist Timer**) and **Dual-Window Projector Mode**.

## Features

1. **Organizer Page (Setup & Control Console)**
   - Automatic category timing rules:
     - **Category A:** `75 minutes` (`01:15:00`)
     - **Category B, C, D, E, F, B–F & any custom category:** `90 minutes` (`01:30:00`)
   - Isolated **Test Timer (10s)** mode (manual start at `00:10`, 100% progress, completely isolated from your selected competition category).
   - Live countdown mirror with **▶ Play (Start)**, **Pause**, **Resume**, **Reset** (in-place reset with confirmation on active exams; stays strictly on the Timer screen), **Show Poster Screen**, and **Show Timer Screen**.
   - **Dual-Window Projector Mode:** Click **Open Projector Window** to pop out a distraction-free participant display (`projector.html` in the web app, or `ParticipantWindow` in desktop mode) synced live in real time.

2. **Poster Page (Participant Pre-Exam Screen)**
   - Pure white (`#FFFFFF`) background with all three original unmodified logos (**Junior Challenge League**, **QMO**, **De Montfort University Cambodia**) arranged symmetrically near the top.
   - Strictly blue competition typography (`#00327D`) dynamically displaying the selected category, time limit, and centered date (`13 DECEMBER 2026`).
   - Clicking anywhere smoothly opens the Timer Page in **manual-start ready state** (full duration, `100%` progress bar, waiting for **Play**).

3. **Minimalist Timer Page (Participant Countdown)**
   - Pure white (`#FFFFFF`) background with zero organizer controls, displaying only:
     - Large bold blue (`#00327D`) countdown digits (`HH:MM:SS` when `>= 60 min`, `MM:SS` below 60 min)
     - Smooth 60 FPS horizontal blue progress bar synchronized to monotonic time (`performance.now()` / `time.monotonic()`)
     - `"Please remain silent during the test"` beneath the progress bar
     - `"Paused"` displayed below only when paused
   - Turns bold red (`#DC2626`) during the final `10` seconds (`00:10` → `00:01`) and displays **`Times Up!`** at `0`.

---

## Publish to GitHub Pages (One-Click Shareable Link)

Because `index.html`, `projector.html`, `web/`, and `assets/` are pure static files (no build step or backend required), anyone can access the app in one click via GitHub Pages:

1. Create a new public repository on GitHub (e.g., `qmo-timer`).
2. Push this folder to GitHub:
   ```bash
   git remote add origin https://github.com/<YOUR_USERNAME>/qmo-timer.git
   git push -u origin main
   ```
3. On GitHub, open **Settings → Pages**:
   - Under **Build and deployment → Source**, choose **Deploy from a branch**.
   - Select branch **`main`** and folder **`/ (root)`**, then click **Save**.
4. After ~30–60 seconds, your one-click link will be live at:
   ```
   https://<YOUR_USERNAME>.github.io/qmo-timer/
   ```

### Preview the Web App Locally

```bash
python3 -m http.server 8000
# Then open http://localhost:8000 in your browser
```

---

## Keyboard Shortcuts

| Key | Action |
|---|---|
| `Space` | Play / Pause / Resume (or Poster → Timer when on Poster) |
| `R` | Reset timer in-place (with confirmation on active competition exams) |
| `Esc` | Exit fullscreen, or return to the Organizer Page |
| `F` (Web) / `F11` (Desktop) | Toggle fullscreen |

---

## Running the Python Desktop App (Optional)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python main.py
```

Run unit tests:
```bash
.venv/bin/python -m unittest discover -s tests -v
```

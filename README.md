# Memorial Zoom Participant Mute Controller

A Windows desktop GUI app (tkinter) designed for memorial services on Zoom. It coordinates two actions in a single click:

- **Mute/unmute a specific Zoom participant** via UI automation of the Zoom participants panel.
- **Set your PC system audio mute to the opposite state**, so you always hear the correct audio source.

Two workflow modes labeled in the UI:

| Button | Participant | PC Audio | Use case |
|---|---|---|---|
| **Mute Target + Unmute PC** | Muted | Unmuted | **SONG** — silence the remote participant, hear local playback |
| **Unmute Target + Mute PC** | Unmuted | Muted | **SPEAKER** — hear the remote participant, silence local audio |

## Features

- **Participant detection** — scans the Zoom participants panel via Windows UI Automation (`pywinauto`) and lists all detected names in a scrollable debug log.
- **Fuzzy name matching** — tokenizes and scores participant names so minor display-name differences still match.
- **PC mute control** — uses the Windows Core Audio API (`pycaw` / `comtypes`) to toggle the system default speaker mute.
- **Zoom UI automation** — focuses the Zoom window, opens the participants panel (`Alt+U`), clicks participant rows, and activates mute/unmute action buttons via `pyautogui` and `pywinauto`.
- **Visual feedback** — status bar shows the result of each action, active button is highlighted green, and the debug log shows participant detection and action steps.

## Important behavior and constraints

- You must be **host or co-host** with permission to mute/unmute participants.
- Zoom UI labels should be **English** for best reliability.
- "Ask to unmute" behavior is controlled by Zoom policy and may not force-unmute a participant.
- The app auto-opens the Zoom participants panel (`Alt+U`) if it is not already visible.
- Participant matching strips parenthetical text and compares token overlap, so partial or decorated names can still match.

## Dependencies

| Package | Purpose |
|---|---|
| `comtypes` | COM interface for Windows audio endpoint |
| `pycaw` | Windows Core Audio API wrapper (mute control) |
| `pyautogui` | Mouse/keyboard automation |
| `pygetwindow` | Zoom window detection and focus |
| `pywinauto` | Windows UI Automation (participants panel, buttons) |

All listed in `requirements.txt`. Python's built-in `tkinter` is used for the GUI.

## Setup (Windows)

1. Open a terminal in this folder.
2. Create and activate a virtual environment:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

3. Install dependencies:

```powershell
pip install -r requirements.txt
```

4. Run:

```powershell
python app.py
```

## Usage

1. Join your Zoom meeting as host/co-host.
2. Click **Show Detected Participants** to scan the Zoom participants panel — names appear in the debug log.
3. Type or paste the target participant's display name into the text field.
4. Click the desired action button (**SONG** or **SPEAKER**).

### Troubleshooting

- If no participants are detected, manually open the Zoom participants panel and click **Show Detected Participants** again.
- If the action is not confirmed, verify the Zoom window is in the foreground and that your role has mute/unmute permission.
- Check the debug log at the bottom of the window for detailed step-by-step output.

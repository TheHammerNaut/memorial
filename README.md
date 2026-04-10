# Memorial Zoom Participant Mute Controller

A small Windows desktop app that controls both:

1. A specific Zoom participant (mute or unmute)
2. Your PC system mute in the opposite state

## Why Python?

Python is a practical way to build this quickly on Windows.

- Easy access to Windows audio controls (`pycaw`)
- Easy desktop automation for Zoom and UI controls (`pyautogui`, `pywinauto`)
- Simple GUI with built-in `tkinter`

## Important behavior and constraints

This app uses participant name matching in the Zoom participants UI.

1. Enter participant display name exactly as shown in Zoom.
2. Click **Mute Target + Unmute PC** or **Unmute Target + Mute PC**.

Notes:

- You must be host/co-host with permission to mute participants.
- Zoom UI labels should be English for best reliability.
- "Ask to unmute" behavior is controlled by Zoom policy and may not force unmute.
- Keep the Zoom participants panel available for best detection quality.

## Setup (Windows)

1. Open terminal in this folder.
1. Create a virtual env:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

1. Install dependencies:

```powershell
pip install -r requirements.txt
```

1. Run:

```powershell
python app.py
```

## Use

1. Join your Zoom meeting as host/co-host.
1. Click Show Detected Participants and find the exact name string shown.
1. Paste or type that name in the participant field.
1. Click the desired action button.

If participant lookup fails:

1. Keep Zoom in foreground and keep participants panel open.
1. Use Show Detected Participants again and select one of the displayed strings.
1. Verify your role has permission to mute/unmute participants.

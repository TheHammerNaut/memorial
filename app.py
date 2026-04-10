import re
import time
import tkinter as tk
from tkinter import messagebox, scrolledtext

import pyautogui
import pygetwindow as gw
from comtypes import CLSCTX_ALL
from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
from pywinauto import Desktop


class MuteControllerApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Memorial Zoom Participant Mute Controller")
        self.root.geometry("640x500")

        self.status_var = tk.StringVar(value="Ready")
        self.pc_mute_var = tk.StringVar(value="PC mute: unknown")
        self.participant_var = tk.StringVar(value="")
        self.last_detected_names = []

        self._build_ui()
        self._refresh_pc_mute_status()

    def _build_ui(self) -> None:
        title = tk.Label(
            self.root,
            text="Control Zoom Participant + PC Mute",
            font=("Segoe UI", 16, "bold"),
            pady=10,
        )
        title.pack()

        info = tk.Label(
            self.root,
            text=(
                "Enter a participant display name and click a button to\n"
                "mute/unmute that participant while setting PC mute to the opposite."
            ),
            justify="center",
        )
        info.pack()

        participant_label = tk.Label(self.root, text="Participant display name:")
        participant_label.pack(pady=(10, 3))

        participant_entry = tk.Entry(
            self.root,
            textvariable=self.participant_var,
            width=42,
            font=("Segoe UI", 10),
        )
        participant_entry.pack()

        detect_button = tk.Button(
            self.root,
            text="Show Detected Participants",
            font=("Segoe UI", 10),
            padx=12,
            pady=6,
            command=self.show_detected_participants,
        )
        detect_button.pack(pady=(8, 4))

        btn_grid = tk.Frame(self.root)
        btn_grid.pack(pady=(14, 10))

        self.mute_button = tk.Button(
            btn_grid,
            text="Mute Target + Unmute PC",
            font=("Segoe UI", 11, "bold"),
            padx=16,
            pady=10,
            command=self.mute_target_and_pc,
        )
        self.mute_button.grid(row=0, column=0, padx=(0, 8), pady=(0, 6), sticky="e")
        tk.Label(btn_grid, text="SONG", font=("Segoe UI", 12, "bold")).grid(
            row=0, column=1, sticky="w",
        )

        self.unmute_button = tk.Button(
            btn_grid,
            text="Unmute Target + Mute PC",
            font=("Segoe UI", 11, "bold"),
            padx=16,
            pady=10,
            command=self.unmute_target_and_pc,
        )
        self.unmute_button.grid(row=1, column=0, padx=(0, 8), pady=(0, 0), sticky="e")
        tk.Label(btn_grid, text="SPEAKER", font=("Segoe UI", 12, "bold")).grid(
            row=1, column=1, sticky="w",
        )

        status = tk.Label(self.root, textvariable=self.status_var, fg="#0b5")
        status.pack()

        pc_status = tk.Label(self.root, textvariable=self.pc_mute_var)
        pc_status.pack(pady=6)

        self.debug_box = scrolledtext.ScrolledText(
            self.root,
            width=74,
            height=10,
            font=("Consolas", 9),
        )
        self.debug_box.pack(padx=10, pady=(4, 10), fill="both", expand=True)
        self.debug_box.insert("1.0", "Detected participants will appear here.\n")
        self.debug_box.configure(state="disabled")

    def _get_endpoint_volume(self):
        devices = AudioUtilities.GetSpeakers()
        interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
        return interface.QueryInterface(IAudioEndpointVolume)

    def _is_pc_muted(self) -> bool:
        volume = self._get_endpoint_volume()
        return bool(volume.GetMute())

    def _set_pc_muted(self, should_mute: bool) -> None:
        volume = self._get_endpoint_volume()
        volume.SetMute(1 if should_mute else 0, None)

    def _refresh_pc_mute_status(self) -> None:
        muted = self._is_pc_muted()
        self.pc_mute_var.set(f"PC mute: {'ON' if muted else 'OFF'}")

    def _focus_zoom_window(self) -> bool:
        candidates = []
        for title in gw.getAllTitles():
            lower = title.lower()
            if "zoom meeting" in lower or lower.startswith("zoom"):
                candidates.append(title)

        if not candidates:
            return False

        zoom_window = gw.getWindowsWithTitle(candidates[0])[0]
        try:
            zoom_window.activate()
            time.sleep(0.15)
        except Exception:
            return False
        return True

    def _debug(self, text: str) -> None:
        self.debug_box.configure(state="normal")
        self.debug_box.insert("end", text + "\n")
        self.debug_box.see("end")
        self.debug_box.configure(state="disabled")

    def _ensure_participants_panel_open(self) -> bool:
        # Alt+U toggles the participants panel, so only send it when needed.
        if self._find_participants_window() is not None:
            return True
        pyautogui.hotkey("alt", "u")
        time.sleep(0.7)
        return self._find_participants_window() is not None

    def _norm(self, value: str) -> str:
        cleaned = re.sub(r"\([^)]*\)", "", value or "")
        cleaned = re.sub(r"\s+", " ", cleaned)
        return cleaned.strip().lower()

    def _tokens(self, value: str):
        return [t for t in re.split(r"[^a-z0-9]+", self._norm(value)) if t]

    def _find_participants_window(self):
        windows = Desktop(backend="uia").windows()
        for win in windows:
            title = (win.window_text() or "").lower()
            if "participants" in title and "zoom" in title:
                return win
        for win in windows:
            title = (win.window_text() or "").lower()
            if "participants" in title:
                return win
        return None

    def _collect_participant_candidates(self):
        participants_win = self._find_participants_window()
        if participants_win is None:
            return []

        candidates = []
        seen = set()

        controls = participants_win.descendants()
        for ctrl in controls:
            try:
                ctype = ctrl.friendly_class_name().lower()
            except Exception:
                ctype = ""
            if ctype not in {"listitem", "text", "dataitem"}:
                continue
            try:
                raw = (ctrl.window_text() or "").strip()
            except Exception:
                continue
            if not raw:
                continue

            normalized = self._norm(raw)
            if not normalized:
                continue

            if len(normalized) < 2 or normalized in seen:
                continue

            skip_words = ["participants", "invite", "mute all", "unmute all", "host"]
            if any(word in normalized for word in skip_words) and len(normalized.split()) < 3:
                continue

            seen.add(normalized)
            candidates.append((raw, ctrl))

        return candidates

    def _best_participant_match(self, target_name: str):
        target_tokens = set(self._tokens(target_name))
        if not target_tokens:
            return None

        best = None
        best_score = -1

        for label, ctrl in self._collect_participant_candidates():
            label_tokens = set(self._tokens(label))
            if not label_tokens:
                continue

            overlap = len(target_tokens.intersection(label_tokens))
            if overlap == 0:
                continue

            score = overlap * 10 - abs(len(label_tokens) - len(target_tokens))
            if score > best_score:
                best_score = score
                best = (label, ctrl)

        return best

    def _matches_action_text(self, text: str, desired: str) -> bool:
        norm = self._norm(text)
        if not norm:
            return False
        if desired == "mute":
            return "mute" in norm and "unmute" not in norm and "all" not in norm
        return (
            "ask to unmute" in norm
            or "unmute" in norm
            or "allow to talk" in norm
            or "allow to unmute" in norm
        ) and "all" not in norm

    def _find_zoom_menu_item(self, desired: str):
        desktop = Desktop(backend="uia")
        for win in desktop.windows():
            try:
                items = win.descendants(control_type="MenuItem")
            except Exception:
                continue
            for item in items:
                text = (item.window_text() or "").strip().lower()
                if self._matches_action_text(text, desired):
                    return item
        return None

    def _collect_visible_menu_like_labels(self):
        labels = []
        desktop = Desktop(backend="uia")
        for win in desktop.windows():
            title = (win.window_text() or "").lower()
            if "zoom" not in title:
                continue
            try:
                controls = win.descendants()
            except Exception:
                continue
            for ctrl in controls:
                try:
                    ctype = ctrl.friendly_class_name().lower()
                    text = (ctrl.window_text() or "").strip()
                except Exception:
                    continue
                if not text:
                    continue
                if ctype in {"menuitem", "text", "button"}:
                    labels.append(text)
        deduped = []
        seen = set()
        for label in labels:
            key = self._norm(label)
            if not key or key in seen:
                continue
            seen.add(key)
            deduped.append(label)
        return deduped

    def _click_inline_action_button(self, participants_win, desired: str) -> bool:
        try:
            buttons = participants_win.descendants(control_type="Button")
        except Exception:
            return False

        for btn in buttons:
            text = (btn.window_text() or "").strip().lower()
            if self._matches_action_text(text, desired):
                try:
                    btn.click_input()
                    return True
                except Exception:
                    continue
        return False

    def _select_participant_row(self, participant_ctrl) -> bool:
        try:
            rect = participant_ctrl.rectangle()
            x = int((rect.left + rect.right) / 2)
            y = int((rect.top + rect.bottom) / 2)
            pyautogui.click(x, y)
            time.sleep(0.12)
            pyautogui.rightClick(x, y)
            time.sleep(0.18)
            return True
        except Exception as exc:
            self._debug(f"Could not select participant row by coordinates: {exc}")
            return False

    def _direct_zoom_menu_action(self, desired: str) -> bool:
        # Zoom often supports first-letter action selection when a context menu is open.
        candidates = ["m"] if desired == "mute" else ["u", "a"]
        for key in candidates:
            try:
                pyautogui.press(key)
                time.sleep(0.08)
                pyautogui.press("enter")
                time.sleep(0.22)
                return True
            except Exception:
                continue
        return False

    def _direct_zoom_menu_action_with_focus(self, desired: str) -> bool:
        # Ensure Zoom has focus, then try direct key action.
        self._focus_zoom_window()
        time.sleep(0.12)
        candidates = ["m"] if desired == "mute" else ["u", "a"]
        
        for key in candidates:
            try:
                self._debug(f"Attempting key press: {key}")
                pyautogui.press(key)
                time.sleep(0.18)
                # No enter needed—Zoom likely fires directly on key
                return True
            except Exception as exc:
                self._debug(f"Key press failed: {exc}")
                continue
        return False

    def _click_visible_action_button(self, desired: str) -> bool:
        # After row click, search for visible Mute/Unmute button in the participants window only.
        participants_win = self._find_participants_window()
        if participants_win is None:
            self._debug("Participants window is not available for button search.")
            return False

        # Wait a bit for button to render after row selection.
        time.sleep(0.18)

        try:
            # Search only Button controls in the participants window.
            buttons = participants_win.descendants(control_type="Button")
            for btn in buttons:
                text = (btn.window_text() or "").strip()
                # Skip very long labels (those are likely not action buttons).
                if len(text) > 50:
                    continue
                if self._matches_action_text(text, desired):
                    self._debug(f"Found visible action button: '{text}'")
                    try:
                        btn.click_input()
                        time.sleep(0.28)
                        return True
                    except Exception as e:
                        self._debug(f"Click failed for button '{text}': {e}")
                        continue
            
            # Log what buttons were found for debugging.
            self._debug(f"No matching button found. Buttons in window: {[b.window_text()[:30] for b in buttons[:5]]}")
            return False
        except Exception as exc:
            self._debug(f"Button search failed: {exc}")
            return False

    def _open_row_action_menu_via_hotspot(self, participant_ctrl) -> bool:
        # In some Zoom builds, actions appear only when hovering/clicking the row's right edge.
        try:
            rect = participant_ctrl.rectangle()
            y = int((rect.top + rect.bottom) / 2)

            # Hover to make row actions visible.
            hover_x = max(rect.left + 8, rect.right - 40)
            pyautogui.moveTo(hover_x, y, duration=0.08)
            time.sleep(0.18)

            # Click likely action hotspots near the right side of the row.
            candidate_x = [rect.right - 10, rect.right - 24, rect.right - 38, rect.right - 52]
            for x in candidate_x:
                safe_x = max(rect.left + 6, x)
                pyautogui.click(safe_x, y)
                time.sleep(0.14)
                labels = self._collect_visible_menu_like_labels()
                if any(self._matches_action_text(label, "mute") for label in labels) or any(
                    self._matches_action_text(label, "unmute") for label in labels
                ):
                    return True
                pyautogui.press("esc")
                time.sleep(0.05)

            return False
        except Exception as exc:
            self._debug(f"Row hotspot menu attempt failed: {exc}")
            return False

    def _keyboard_menu_fallback(self, desired: str) -> bool:
        try:
            pyautogui.hotkey("shift", "f10")
            time.sleep(0.2)
            if desired == "mute":
                pyautogui.press("m")
                pyautogui.press("enter")
                return True
            pyautogui.press("u")
            pyautogui.press("enter")
            return True
        except Exception:
            return False

    def _click_participant_action(self, target_name: str, desired: str) -> bool:
        participants_win = self._find_participants_window()
        if participants_win is None:
            self._debug("Participants window not found.")
            return False

        match = self._best_participant_match(target_name)
        if match is None:
            self._debug(f"No participant match found for: {target_name}")
            return False

        label, participant_ctrl = match
        self._debug(f"Matched target '{target_name}' to '{label}'.")

        # Click the participant row to select it and reveal action buttons.
        try:
            rect = participant_ctrl.rectangle()
            x = int((rect.left + rect.right) / 2)
            y = int((rect.top + rect.bottom) / 2)
            pyautogui.click(x, y)
            time.sleep(0.24)
        except Exception as exc:
            self._debug(f"Could not click participant row: {exc}")
            return False

        # Now look for the visible Mute/Unmute button and click it directly.
        self._debug(f"Looking for visible '{desired}' action button...")
        if self._click_visible_action_button(desired):
            self._debug(f"Action '{desired}' completed successfully.")
            return True

        self._debug(f"Could not find or click action button for '{desired}'.")
        return False

    def show_detected_participants(self) -> None:
        self._focus_zoom_window()
        if not self._ensure_participants_panel_open():
            self.debug_box.configure(state="normal")
            self.debug_box.delete("1.0", "end")
            self.debug_box.insert("1.0", "Could not open/find Zoom participants panel.\n")
            self.debug_box.insert("end", "Manually open Participants in Zoom, then retry.\n")
            self.debug_box.configure(state="disabled")
            self.status_var.set("Participants window not found")
            return

        names = [name for name, _ in self._collect_participant_candidates()]
        self.last_detected_names = names

        self.debug_box.configure(state="normal")
        self.debug_box.delete("1.0", "end")
        if not names:
            self.debug_box.insert("1.0", "No participant names detected.\n")
            self.debug_box.insert("end", "Keep Zoom participants panel open and try again.\n")
            self.status_var.set("No participants detected")
        else:
            self.debug_box.insert("1.0", "Detected participant-like entries:\n")
            for idx, name in enumerate(names[:120], start=1):
                self.debug_box.insert("end", f"{idx}. {name}\n")
            if len(names) > 120:
                self.debug_box.insert("end", f"... and {len(names) - 120} more\n")
            self.status_var.set(f"Detected {len(names)} participant-like entries")
        self.debug_box.configure(state="disabled")

    def _run_target_action(self, target_should_mute: bool) -> None:
        target_name = self.participant_var.get().strip()
        if not target_name:
            messagebox.showwarning("Missing Participant", "Enter participant display name.")
            return

        try:
            # Keep local PC mute opposite of target participant action.
            self._set_pc_muted(not target_should_mute)
            zoom_focused = self._focus_zoom_window()
            participants_ready = self._ensure_participants_panel_open()

            if not participants_ready:
                self._refresh_pc_mute_status()
                self.status_var.set("PC updated. Participants window not found")
                self._debug("Participants window not found after attempting to open it.")
                return

            desired = "mute" if target_should_mute else "unmute"
            updated = self._click_participant_action(target_name, desired)

            self._refresh_pc_mute_status()
            pc_now_muted = self._is_pc_muted()
            pc_state = "muted" if pc_now_muted else "unmuted"
            target_state = "muted" if target_should_mute else "unmuted"

            if updated and zoom_focused:
                self.status_var.set(
                    f"{target_name}: {target_state} | PC: {pc_state}"
                )
            elif updated:
                self.status_var.set(
                    f"{target_name}: {target_state} | PC: {pc_state} (Zoom focus not confirmed)"
                )
            else:
                self.status_var.set(
                    f"{target_name}: action not confirmed | PC: {pc_state}"
                )
        except Exception as exc:
            messagebox.showerror("Error", str(exc))
            self.status_var.set("Error while controlling participant")

    def _highlight_button(self, active: tk.Button, inactive: tk.Button) -> None:
        active.configure(bg="#4CAF50", activebackground="#66BB6A")
        inactive.configure(bg="SystemButtonFace", activebackground="SystemButtonFace")

    def mute_target_and_pc(self) -> None:
        self._highlight_button(self.mute_button, self.unmute_button)
        self._run_target_action(target_should_mute=True)

    def unmute_target_and_pc(self) -> None:
        self._highlight_button(self.unmute_button, self.mute_button)
        self._run_target_action(target_should_mute=False)


def main() -> None:
    root = tk.Tk()
    app = MuteControllerApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()

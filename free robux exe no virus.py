import tkinter as tk
import urllib.request
import base64
import threading
import tempfile
import os
import math
import random
import wave
import struct
import winsound
import hashlib
import hmac

# Salted SHA-256 hash of 97578435793889
CODE_SALT = "party_salt_2026"
SECRET_CODE_HASH = "4c3fcb0c360f6865c7ac7f2a8bf8ef911526e30e5a677658e0585593b650fd0e"

ABLE_TO_USE_ESC_TO_EXIT = False    # Set to True or False
LEFT_IMAGE_URL = "https://plain-wnam-prod-public.komododecks.com/202612/19/ZUcddimnEat9m4imSeJj/image.png"


def generate_alt_wail_wav():
    sample_rate = 44100
    cycle_duration = 1.6  # Seconds per up-and-down alternate wail pulse
    total_duration = cycle_duration * 4  # 4 seamless pulses per loop
    total_samples = int(sample_rate * total_duration)

    frames = bytearray()
    phase1 = 0.0
    phase2 = 0.0
    rng = random.Random(42)

    for i in range(total_samples):
        t = i / sample_rate

        sweep = 0.5 - 0.5 * math.cos(2 * math.pi * (t / cycle_duration))
        freq1 = 290.0 + 310.0 * (sweep ** 1.15)
        freq2 = freq1 * 1.19 + 5.0 * math.sin(2 * math.pi * 2.0 * t)

        phase1 += 2 * math.pi * freq1 / sample_rate
        phase2 += 2 * math.pi * freq2 / sample_rate

        horn1 = math.tanh(1.8 * math.sin(phase1))
        horn2 = math.tanh(1.5 * math.sin(phase2))

        static_gate = 0.35 + 0.65 * (0.5 + 0.5 * math.sin(2 * math.pi * 1.25 * t))
        static = (rng.uniform(-1.0, 1.0) * 0.055) * static_gate
        radio_hum = 0.03 * math.sin(2 * math.pi * 60.0 * t)

        sample = (0.22 * horn1) + (0.16 * horn2) + static + radio_hum
        sample = max(-0.55, min(0.55, sample))
        frames.extend(struct.pack("<h", int(sample * 32767)))

    fd, wav_path = tempfile.mkstemp(suffix=".wav")
    os.close(fd)
    with wave.open(wav_path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(bytes(frames))

    return wav_path


class PartyScreen:
    def __init__(self, root):
        self.root = root
        self.root.title("Lets Party")
        self.temp_wav_path = None
        self.left_photo = None

        # Launch in full screen
        self.root.attributes("-fullscreen", True)
        self.root.configure(bg="#121212")

        # Intercept the window close button (X) and Alt+F4
        self.root.protocol("WM_DELETE_WINDOW", self.disable_close)

        # Main wrapper centered on screen
        self.main_frame = tk.Frame(root, bg="#121212")
        self.main_frame.pack(expand=True)

        # Left side: image slot
        self.image_label = tk.Label(
            self.main_frame,
            bg="#121212"
        )
        self.image_label.pack(side="left", padx=(0, 60))

        # Right side: party text + code input container
        self.container = tk.Frame(self.main_frame, bg="#121212")
        self.container.pack(side="left")

        # Main party text
        self.label = tk.Label(
            self.container,
            text="now hacking",
            fg="#ffffff",
            bg="#121212",
            font=("Consolas", 80, "bold")
        )
        self.label.pack(pady=(0, 30))

        # Prompt label above the text box
        self.prompt_label = tk.Label(
            self.container,
            text="you have been hacked, type the code to close",
            fg="#b0b0b0",
            bg="#121212",
            font=("Consolas", 22)
        )
        self.prompt_label.pack(pady=(0, 12))

        # Masked text input box
        self.code_entry = tk.Entry(
            self.container,
            show="*",
            font=("Consolas", 24),
            justify="center",
            bg="#1e1e1e",
            fg="#ffffff",
            insertbackground="#ffffff",
            relief="flat",
            width=20
        )
        self.code_entry.pack(ipady=8)
        self.code_entry.focus_set()

        # Submit on Enter key
        self.code_entry.bind("<Return>", self.check_code)

        # Submit button
        self.submit_btn = tk.Button(
            self.container,
            text="Submit",
            command=self.check_code,
            font=("Consolas", 18, "bold"),
            bg="#2e7d32",
            fg="#ffffff",
            activebackground="#1b5e20",
            activeforeground="#ffffff",
            relief="flat",
            padx=24,
            pady=8,
            cursor="hand2"
        )
        self.submit_btn.pack(pady=(16, 0))

        # Feedback label for wrong codes or image status
        self.status_label = tk.Label(
            self.container,
            text="",
            fg="#ff5252",
            bg="#121212",
            font=("Consolas", 16)
        )
        self.status_label.pack(pady=(12, 0))

        # Enable or disable the Esc key based on the toggle
        if ABLE_TO_USE_ESC_TO_EXIT:
            self.root.bind("<Escape>", lambda event: self.trigger_close())

        # Load the PNG directly in the background
        threading.Thread(target=self.load_left_image, daemon=True).start()

        # Generate and loop the synthesized audio immediately
        self.start_music()

    def load_left_image(self):
        try:
            script_dir = os.path.dirname(os.path.abspath(__file__))
            local_candidates = [
                os.path.join(script_dir, "image.png"),
                os.path.join(script_dir, "computer.png"),
            ]
            local_file = next((p for p in local_candidates if os.path.exists(p)), None)

            if local_file:
                with open(local_file, "rb") as f:
                    png_bytes = f.read()
            else:
                req = urllib.request.Request(
                    LEFT_IMAGE_URL,
                    headers={
                        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
                        "Referer": "https://kommodo.ai",
                    },
                )
                with urllib.request.urlopen(req, timeout=10) as response:
                    png_bytes = response.read()

            b64_data = base64.b64encode(png_bytes).decode("ascii")
            self.root.after(0, lambda: self.set_left_image(b64_data))
        except Exception as e:
            self.root.after(
                0,
                lambda err=e: self.status_label.config(text=f"Image error: {err}")
            )

    def set_left_image(self, b64_data):
        try:
            self.left_photo = tk.PhotoImage(data=b64_data)
            self.image_label.config(image=self.left_photo)
        except tk.TclError as e:
            self.status_label.config(text=f"PNG display error: {e}")

    def start_music(self):
        self.temp_wav_path = generate_alt_wail_wav()
        winsound.PlaySound(
            self.temp_wav_path,
            winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_LOOP
        )

    def cleanup_files(self):
        winsound.PlaySound(None, winsound.SND_PURGE)
        if self.temp_wav_path and os.path.exists(self.temp_wav_path):
            try:
                os.remove(self.temp_wav_path)
            except OSError:
                pass

    def trigger_close(self):
        self.cleanup_files()
        self.image_label.pack_forget()
        self.prompt_label.pack_forget()
        self.code_entry.pack_forget()
        self.submit_btn.pack_forget()
        self.status_label.pack_forget()

        self.label.config(text="now closeing virus", fg="#69f0ae", pady=0)
        self.root.after(1500, self.close_app)

    def verify_code(self, entered_text):
        candidate_hash = hashlib.sha256(
            (CODE_SALT + entered_text).encode("utf-8")
        ).hexdigest()
        return hmac.compare_digest(candidate_hash, SECRET_CODE_HASH)

    def check_code(self, event=None):
        if self.verify_code(self.code_entry.get().strip()):
            self.trigger_close()
        else:
            self.status_label.config(text="Wrong code! The hacking keeps going.")
            self.code_entry.delete(0, tk.END)

    def close_app(self):
        self.cleanup_files()
        self.root.destroy()

    def disable_close(self):
        pass


if __name__ == "__main__":
    root = tk.Tk()
    PartyScreen(root)
    root.mainloop()

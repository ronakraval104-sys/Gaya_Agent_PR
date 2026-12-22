"""Gaya's voice: Native Windows OneCore synthesizer with Microsoft Heera (English - India)
as the divine Bodhi Vanguard voice, with full library switching (Susan, Hazel, Zira).

    say("At your command, R0n.")            queue it
    say("R0n, ...", interrupt=True)         drop the queue and say this immediately
    stop()                                  silence
All local and instant. Settings stored in ~/.gaya/voice/voice_config.json.
"""
import glob
import json
import os
import queue
import re
import site
import threading
import time

HOME = os.path.expanduser("~")
VOICE_DIR = os.path.join(HOME, ".gaya", "voice")
CLIPS_DIR = os.path.join(VOICE_DIR, "clips")
CLIPS_MANIFEST = os.path.join(CLIPS_DIR, "manifest.json")
CONFIG_PATH = os.path.join(VOICE_DIR, "voice_config.json")
DEFAULT_VOICE = "Piper Neural (Amy - Ultra Natural)"
DEFAULT_LENGTH_SCALE = 1.24
DEFAULT_DYNAMIC_DB = -18.0
PIPER_MODEL_PATH = os.path.join(HOME, ".local", "share", "piper", "voices", "en_US-amy-medium.onnx")


def _norm_clip_key(text):
    t = (text or "").strip().lower()
    t = re.sub(r"[.,!?;:'\"]+", "", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t


def _load_clip_manifest():
    try:
        if os.path.exists(CLIPS_MANIFEST):
            with open(CLIPS_MANIFEST, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                return data
    except Exception:
        pass
    return {}

def get_user_profile():
    prof_path = os.path.join(HOME, ".gaya", "user_profile.json")
    if os.path.exists(prof_path):
        try:
            return json.load(open(prof_path, "r", encoding="utf-8"))
        except Exception:
            pass
    return {"name": "Ronak", "prefix": "R0n"}

WARM = [
    "I, Gaya, am ready to assist you now.",
    "Council is reviewing the work done.",
    "Council has passed checks.",
    "Council found issues. Fixes needed.",
    "Coding is done.",
    "Generation is done.",
    "Work is done.",
    "Input needed.",
    "Allow, or deny?",
    "Done.",
    "Sent.",
    "On it.",
    "Didn't catch that.",
    "Opening the deck.",
    "Muted.",
    "Voice off.",
    "Allowed.",
    "Denied.",
    "Handed back to Antigravity."
]


def _get_config():
    try:
        if os.path.exists(CONFIG_PATH):
            return json.load(open(CONFIG_PATH, "r", encoding="utf-8"))
    except Exception:
        pass
    return {"voice_name": DEFAULT_VOICE, "rate": -2, "length_scale": DEFAULT_LENGTH_SCALE, "volume": 85}


def _save_config(cfg):
    try:
        os.makedirs(VOICE_DIR, exist_ok=True)
        json.dump(cfg, open(CONFIG_PATH, "w", encoding="utf-8"), indent=2)
    except Exception:
        pass


def get_available_voices():
    """Returns list of all available OneCore and Desktop SAPI voices."""
    out = []
    try:
        import win32com.client
        cat = win32com.client.Dispatch("SAPI.SpObjectTokenCategory")
        cat.SetId(r"HKEY_LOCAL_MACHINE\SOFTWARE\Microsoft\Speech_OneCore\Voices")
        for t in cat.EnumerateTokens():
            desc = t.GetDescription()
            out.append({"id": t.Id, "name": desc, "type": "OneCore"})
    except Exception:
        pass

    try:
        import win32com.client
        sp = win32com.client.Dispatch("SAPI.SpVoice")
        for v in sp.GetVoices():
            desc = v.GetDescription()
            if not any(o["name"] == desc for o in out):
                out.append({"id": v.Id, "name": desc, "type": "Desktop"})
    except Exception:
        pass

    return out


def clean_for_speech(text):
    if not text:
        return ""
    # Strip trailing or leading nickname filler ("Ros", "R0n", "Boss") so lines stay crisp
    text = re.sub(r"^\s*(?:ros|r0n|boss)[,:]?\s+", "", text, flags=re.I)
    text = re.sub(r"[,;\s]+(?:ros|r0n|boss)([.!?]?)\s*$", r"\1", text, flags=re.I)
    # Fix any legacy "cloud sessions" / "claude code"
    text = re.sub(r'\b(clowd|cloud|claude)\s+sessions?\b', 'Antigravity sessions', text, flags=re.I)
    text = re.sub(r'\b(clowd|cloud|claude)\s+code\b', 'Antigravity', text, flags=re.I)
    text = re.sub(r'\bclaude\b', 'Antigravity', text, flags=re.I)
    return text.strip()


def sentences(text):
    text = clean_for_speech(text)
    parts = re.split(r"(?<=[.!?])\s+|\n+", text.strip())
    return [p.strip() for p in parts if p.strip()]


class Speaker:
    def __init__(self, on_state=None):
        self.q = queue.Queue()
        self.on_state = on_state or (lambda s: None)
        self.muted = False
        self.ready = False
        self.is_speaking = False
        self.gen = 0
        self._sp = None
        self._tokens = {}
        self.current_voice_name = DEFAULT_VOICE
        threading.Thread(target=self._worker, daemon=True).start()

    def say(self, text, interrupt=False):
        if not text or self.muted:
            return
        text = clean_for_speech(text)
        if not text:
            return
        if interrupt:
            self.stop()
        g = self.gen
        # Prefer exact full-phrase pre-recorded OmniVoice clip before splitting
        if self._find_clip(text):
            self.q.put((g, text))
            return
        for s in sentences(text):
            self.q.put((g, s))

    def _find_clip(self, text):
        try:
            mtime = os.path.getmtime(CLIPS_MANIFEST) if os.path.exists(CLIPS_MANIFEST) else 0
            if mtime != getattr(self, "_clips_mtime", -1):
                self._clips_map = _load_clip_manifest()
                self._clips_mtime = mtime
            fname = getattr(self, "_clips_map", {}).get(_norm_clip_key(text))
            if fname:
                path = os.path.join(CLIPS_DIR, fname)
                if os.path.exists(path):
                    return path
        except Exception:
            pass
        return None

    def _play_wav_clip(self, path):
        try:
            import wave
            import numpy as np
            import sounddevice as sd
            with wave.open(path, "rb") as w:
                sr = w.getframerate()
                raw = w.readframes(w.getnframes())
            audio = np.frombuffer(raw, dtype=np.int16)
            sd.play(audio, sr)
            sd.wait()
            time.sleep(0.10)
            return True
        except Exception:
            try:
                import winsound
                winsound.PlaySound(path, winsound.SND_FILENAME)
                return True
            except Exception:
                return False

    def stop(self):
        self.gen += 1
        try:
            while True:
                self.q.get_nowait()
        except queue.Empty:
            pass
        if self._sp:
            try:
                # SVSFPurgeBeforeSpeak = 2
                self._sp.Speak("", 2)
            except Exception:
                pass

    def set_voice(self, name_part):
        if "piper" in name_part.lower() or "amy" in name_part.lower() or "neural" in name_part.lower():
            if getattr(self, "_piper_voice", None):
                self.use_piper = True
                self.current_voice_name = "Piper Neural (Amy - Ultra Natural)"
                _save_config({"voice_name": self.current_voice_name, "rate": getattr(self._sp, "Rate", 0), "volume": self.volume})
                return True
        self.use_piper = False
        for name, tok in self._tokens.items():
            if name_part.lower() in name.lower():
                try:
                    self._sp.Voice = tok
                    self.current_voice_name = name
                    _save_config({"voice_name": name, "rate": self._sp.Rate, "volume": self.volume})
                    return True
                except Exception:
                    pass
        return False

    def set_volume(self, vol):
        try:
            v = max(0, min(100, int(vol)))
            self.volume = v
            if self._sp:
                db_atten = float(getattr(self, "dynamic_db", DEFAULT_DYNAMIC_DB))
                self._sp.Volume = max(0, min(100, int(round(v * (10.0 ** (db_atten / 20.0))))))
            cfg = _get_config()
            cfg["volume"] = v
            _save_config(cfg)
            return True
        except Exception:
            return False

    def _load(self):
        import pythoncom
        pythoncom.CoInitialize()
        import win32com.client

        sp = win32com.client.Dispatch("SAPI.SpVoice")
        self._tokens = {}
        self.use_piper = False
        self._piper_voice = None
        self.volume = 100

        # Try to load Piper Neural voice
        try:
            if os.path.exists(PIPER_MODEL_PATH):
                import piper
                self._piper_voice = piper.PiperVoice.load(PIPER_MODEL_PATH)
        except Exception as e:
            import logging
            logging.warning("Piper neural TTS unavailable: %s", e)

        # 1. Load OneCore voices (Heera, Susan, Hazel, Zira, etc.)
        try:
            cat = win32com.client.Dispatch("SAPI.SpObjectTokenCategory")
            cat.SetId(r"HKEY_LOCAL_MACHINE\SOFTWARE\Microsoft\Speech_OneCore\Voices")
            for t in cat.EnumerateTokens():
                self._tokens[t.GetDescription()] = t
        except Exception:
            pass

        # 2. Add Desktop voices as fallback
        try:
            for v in sp.GetVoices():
                desc = v.GetDescription()
                if desc not in self._tokens:
                    self._tokens[desc] = v
        except Exception:
            pass

        # Set voice based on user configuration
        cfg = _get_config()
        wanted = cfg.get("voice_name", DEFAULT_VOICE)
        self.volume = int(cfg.get("volume", 85))
        self.length_scale = float(cfg.get("length_scale", DEFAULT_LENGTH_SCALE))
        self.dynamic_db = float(cfg.get("dynamic_db", DEFAULT_DYNAMIC_DB))
        self._clips_mtime = -1
        self._clips_map = _load_clip_manifest()

        if ("piper" in wanted.lower() or "amy" in wanted.lower() or "neural" in wanted.lower()) and self._piper_voice:
            self.use_piper = True
            self.current_voice_name = "Piper Neural (Amy - Ultra Natural)"
        else:
            matched = False
            for name, tok in self._tokens.items():
                if wanted.lower() in name.lower():
                    sp.Voice = tok
                    self.current_voice_name = name
                    matched = True
                    break

            # Fallback to Heera if not matched
            if not matched:
                for name, tok in self._tokens.items():
                    if "heera" in name.lower() or "zira" in name.lower() or "hazel" in name.lower():
                        sp.Voice = tok
                        self.current_voice_name = name
                        break

        sp.Rate = int(cfg.get("rate", 0))
        sp.Volume = max(0, min(100, int(round(self.volume * (10.0 ** (self.dynamic_db / 20.0))))))
        self._sp = sp
        self.ready = True
        self.on_state("tts-ready:%s" % self.current_voice_name)

    def _worker(self):
        try:
            self._load()
        except Exception as e:
            self.on_state("tts-error: %s" % e)
            return

        while True:
            g, text = self.q.get()
            if g != self.gen:
                continue
            try:
                self.is_speaking = True
                self.on_state("speaking")
                clean_text = clean_for_speech(text)
                import logging
                logging.info("tts: speaking %r (voice=%s, vol=%d)", clean_text[:80], getattr(self, "current_voice_name", "?"), getattr(self, "volume", 100))

                # 1. Play pre-recorded OmniVoice whisper clip if available (exact -20 dB + slight reverb)
                clip_path = self._find_clip(clean_text)
                if clip_path and self._play_wav_clip(clip_path):
                    logging.info("tts: played OmniVoice clip %s", os.path.basename(clip_path))
                    continue

                # 2. Otherwise use standard TTS (Piper / OneCore) at reduced decibels for dynamic/calendar lines
                if getattr(self, "use_piper", False) and self._piper_voice:
                    try:
                        import piper
                        import sounddevice as sd
                        import numpy as np
                        ls = max(0.8, min(1.8, float(getattr(self, "length_scale", DEFAULT_LENGTH_SCALE))))
                        syn_cfg = piper.SynthesisConfig(length_scale=ls) if hasattr(piper, "SynthesisConfig") else None
                        chunks = list(self._piper_voice.synthesize(clean_text, syn_config=syn_cfg)) if syn_cfg else list(self._piper_voice.synthesize(clean_text))
                        raw_bytes = b"".join(c.audio_int16_bytes for c in chunks)
                        audio = np.frombuffer(raw_bytes, dtype=np.int16)
                        db_atten = float(getattr(self, "dynamic_db", DEFAULT_DYNAMIC_DB))
                        vol_frac = max(0.0, min(1.0, float(self.volume) / 100.0)) * (10.0 ** (db_atten / 20.0))
                        audio = np.clip(np.round(audio.astype(np.float32) * vol_frac), -32768, 32767).astype(np.int16)
                        sd.play(audio, self._piper_voice.config.sample_rate)
                        sd.wait()
                        time.sleep(0.18)
                    except Exception as piper_err:
                        logging.warning("Piper playback error, falling back to OneCore: %s", piper_err)
                        self._sp.Speak(clean_text, 0)
                else:
                    self._sp.Speak(clean_text, 0)
            except Exception as e:
                import logging
                logging.error("tts-error: %s", e)
                self.on_state("tts-error: %s" % e)
            finally:
                self.is_speaking = False
                if self.q.empty():
                    self.on_state("idle")


if __name__ == "__main__":
    import sys
    s = Speaker(print)
    while not s.ready:
        time.sleep(0.2)
    msg = " ".join(sys.argv[1:]) or "Greetings, Ros. The sacred Bodhi voice of Gaya is awakened."
    s.say(msg)
    time.sleep(1)
    while not s.q.empty():
        time.sleep(0.2)
    time.sleep(3)

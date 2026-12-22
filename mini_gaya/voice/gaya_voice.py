"""Glue: the voice engine inside the sprite process.

VoiceEngine(sprite): starts the Speaker (Kokoro) and the Listener (push-to-talk +
Whisper) on background threads; everything that touches the UI comes back
through Qt signals so it runs on the GUI thread.

Three lanes for what Boss says (voice/intents.py decides):
  command / routine / open   J does it on this PC
  ask                        J answers from this PC (voice/brain.py) and speaks the answer
  tell / new                 into a Claude Code session, only by an explicit verb
"""
import datetime as dt
import logging
import os
import sys
import threading
import time

from PySide6.QtCore import QObject, Signal

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import brain  # noqa: E402
import intents  # noqa: E402
from stt import Listener  # noqa: E402
from tts import Speaker  # noqa: E402


class VoiceEngine(QObject):
    heard = Signal(str, float, float)       # text, stt seconds, audio seconds
    state = Signal(str)
    answered = Signal(str, str, str)        # reply, detail, what Boss said
    wake = Signal()

    def __init__(self, sprite, wake_word_enabled=True):
        super().__init__()
        self.sprite = sprite
        self.enabled = True
        self.wake_word_enabled = wake_word_enabled
        self.stt_dev = "?"
        self.speaker = Speaker(on_state=self.state.emit)
        self.listener = Listener(
            on_text=lambda t, dt_, a: self.heard.emit(t, dt_, a),
            on_state=self.state.emit,
            on_wake=lambda: self.wake.emit(),
            speaker=self.speaker,
            wake_word_enabled=self.wake_word_enabled
        )
        self.heard.connect(self._on_heard)
        self.state.connect(self._on_state)
        self.answered.connect(self._on_answered)
        self.wake.connect(self._on_wake)
        self.listener.start()
        self.last_session = None

    def set_wake_enabled(self, enabled):
        self.wake_word_enabled = bool(enabled)
        if self.listener:
            self.listener.set_wake_enabled(enabled)

    def _on_wake(self):
        sp = self.sprite
        sp.listening = True
        sp.anim["pulse"] = 1.0
        if hasattr(sp, "sound"):
            sp.sound.play("notify")
        sp.toast("spawning", "Hey Gaya", "Listening for your command...")
        sp.update()
        from PySide6.QtCore import QTimer
        QTimer.singleShot(6500, self._clear_wake_listening)

    def _clear_wake_listening(self):
        if self.listener and time.time() >= getattr(self.listener, "active_window_until", 0.0):
            self.sprite.listening = False
            self.sprite.update()

    # ---------------------------------------------------------------- speaking
    def say(self, text, interrupt=False):
        if self.enabled and not self.speaker.muted:
            self.speaker.say(text, interrupt=interrupt)

    def mute(self, on):
        self.speaker.muted = on
        if on:
            self.speaker.stop()

    def off(self):
        self.enabled = False
        self.listener.enabled = False
        self.speaker.stop()

    def on(self):
        self.enabled = True
        self.listener.enabled = True

    # ---------------------------------------------------------------- state -> UI
    def _on_state(self, s):
        sp = self.sprite
        if s == "listening":
            sp.listening = True
            sp.anim["pulse"] = 1.0
        elif s in ("thinking", "idle"):
            sp.listening = False
        elif s.startswith("stt-ready"):
            self.stt_dev = s.split(":", 1)[-1]
            logging.info("voice: STT ready on %s", self.stt_dev)
            self.say("Voice is ready.")
        elif s.startswith("stt-error") or s.startswith("tts-error"):
            logging.error("voice: %s", s)
        sp.update()

    # ---------------------------------------------------------------- what Boss said
    def _on_heard(self, text, dt_, audio_s):
        sp = self.sprite
        sp.listening = False
        sp.update()
        logging.info("voice heard (%.1fs audio, %.2fs stt): %r", audio_s, dt_, text)
        kind, payload, reply = intents.route(text, len(sp.requests))
        shown = text.strip()[:80]
        logging.info("voice route: %s %r", kind, payload if isinstance(payload, str) else
                     (payload[0] if isinstance(payload, tuple) else payload))
        try:
            if kind == "none":
                sp.toast("info", "Didn't catch that", "")
            elif kind == "approve":
                sp.decide(sp.requests[0], payload)
                sp.toast("approved" if payload == "allow" else "hold", "Voice: %s" % payload, shown)
            elif kind == "command":
                if payload[0] == "greet":
                    waiting = [r["title"] for r in sp.sessions if r.get("status") == "waiting"]
                    if waiting:
                        reply += (" %d sessions are waiting for you." % len(waiting)) if len(waiting) > 1 \
                            else " %s is waiting for you." % waiting[0][:40]
                self._command(payload[0], payload[1], shown)
            elif kind == "routine":
                name, r = payload
                sp.toast("approved", "Routine: %s" % name, shown)
                for step in r.get("steps", []):
                    if "say" in step:
                        self.say(step["say"])
                    else:
                        intents.launch(step)
                reply = ""
            elif kind == "open":
                name, exe, args = payload
                if exe:
                    intents.launch({"app": exe, "args": args})
                    sp.toast("approved", "Opening %s" % name, shown)
                else:
                    sp.toast("hold", "Unknown app: %s" % name, "add it to voice/intents.py APPS")
            elif kind == "tell":
                target, msg = payload
                sid = self._find_session(target)
                if sid:
                    from sprite_chat import deliver
                    deliver(sp, sid, msg, submit=True, route="auto")
                    sp.toast("approved", "Voice → %s" % target, msg[:80])
                else:
                    reply = "I can't find a session called %s. Say 'new session' to start one." % target
                    sp.toast("hold", "No session matches '%s'" % target, "nothing was sent")
            elif kind == "new":
                from sprite_chat import deliver
                deliver(sp, None, payload, submit=True, route="auto")
                sp.toast("approved", "Voice → new session", payload[:80])
            elif kind == "ask":
                sp.toast("info", "Gaya is thinking", shown)
                sp.anim["pulse"] = 1.0
                rows = [dict(r) for r in sp.sessions]            # snapshot for the worker thread
                threading.Thread(target=self._think, args=(payload, rows, shown), daemon=True).start()
        except Exception as e:
            logging.exception("voice action failed")
            reply = "That didn't work, Ros: %s" % str(e)[:60]
        if reply:
            self.say(reply, interrupt=True)

    def _think(self, question, rows, shown):
        try:
            reply, detail = brain.answer(question, rows)
        except Exception as e:
            logging.exception("brain failed")
            reply, detail = "That didn't work, Ros: %s" % str(e)[:60], ""
        self.answered.emit(reply, detail, shown)

    def _on_answered(self, reply, detail, shown):
        logging.info("brain: %r -> %r", shown, reply[:120])
        self.say(reply, interrupt=True)
        self.sprite.toast("info", reply[:90], detail[:100])

    def _command(self, kind, m, shown):
        sp = self.sprite
        if kind == "deck":
            sp.panel.open()
            sp.panel.show_tab(0)
        elif kind == "deck_close":
            sp.panel.hide()
        elif kind == "sessions":
            sp.panel.open()
            sp.panel.show_tab(2)
            self.say(brain.sessions_summary([dict(r) for r in sp.sessions]), interrupt=True)
        elif kind == "jump":
            row = self._find_session_row(m.group(3))
            if row:
                from sprite_ui import focus_session
                focus_session(row)
                self.say("Jumping in.")
            else:
                self.say("I can't find that session.")
        elif kind == "mute":
            self.mute(True)
        elif kind == "unmute":
            self.mute(False)
            self.say("Unmuted.")
        elif kind == "voice_off":
            self.say("Voice off.")
            self.off()
        elif kind == "wake_off":
            self.set_wake_enabled(False)
            self.say("Listening paused.")
            if hasattr(self.sprite, "_save"):
                self.sprite._save()
            if hasattr(self.sprite, "panel") and hasattr(self.sprite.panel, "_sync"):
                self.sprite.panel._sync()
        elif kind == "wake_on":
            self.set_wake_enabled(True)
            self.say("Listening active.")
            if hasattr(self.sprite, "_save"):
                self.sprite._save()
            if hasattr(self.sprite, "panel") and hasattr(self.sprite.panel, "_sync"):
                self.sprite.panel._sync()
        elif kind == "come":
            sp.fly_to_cursor()
        elif kind == "hide":
            sp.toggle()
        elif kind == "roam":
            sp.roam = True
        elif kind == "stay":
            sp.roam = False
            sp.target = sp.glide = None
        elif kind == "time":
            now = dt.datetime.now()
            if "date" in m.group(0) or "day" in m.group(0):
                self.say("It's %s, the %d of %s." % (now.strftime("%A"), now.day, now.strftime("%B")))
            else:
                self.say(now.strftime("It's %I:%M %p.").replace(" 0", " "))
        elif kind == "security":
            from mini_gaya.security.agentshield import scan_text, scan_mcp_config
            findings = []
            cfg_path = os.path.expanduser("~/.gemini/config/mcp_config.json")
            if os.path.exists(cfg_path):
                try:
                    findings.extend(scan_mcp_config(json.load(open(cfg_path, "r", encoding="utf-8"))))
                except Exception:
                    pass
            env_path = os.path.join(os.getcwd(), ".env")
            if os.path.exists(env_path):
                try:
                    findings.extend(scan_text(open(env_path, "r", encoding="utf-8").read()))
                except Exception:
                    pass
            if findings:
                self.say("Security check finished. %d items detected." % len(findings))
                sp.toast("hold", "AgentShield: %d findings" % len(findings), findings[0].description)
            else:
                self.say("Security check done. All clear.")
                sp.toast("approved", "AgentShield: All Clear", "0 security risks detected")
        sp.toast("info", "Voice: %s" % kind, shown)

    # ---------------------------------------------------------------- helpers
    def _find_session_row(self, name):
        name = (name or "").lower().strip()
        if not name:
            return None
        words = name.split()
        best = None
        fallback = None
        for r in self.sprite.sessions:
            t = (r.get("title") or "").lower()
            p = (r.get("project_name") or "").lower()
            hay = (t + " " + p).strip()
            matched = (name in hay) or (t and t in name) or (words and all(w in hay for w in words))
            if not matched:
                continue
            is_active = r.get("live", True) and r.get("status") != "closed"
            if is_active:
                if best is None or r.get("status") in ("working", "waiting", "idle"):
                    best = r
            elif fallback is None:
                fallback = r
        return best or fallback

    def _find_session(self, name):
        row = self._find_session_row(name)
        return row.get("sid") if row else None

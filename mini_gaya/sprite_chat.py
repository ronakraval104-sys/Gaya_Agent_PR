"""Talk to mini J: a composer that sends your message into a Claude Code
session - the one that's open ("all docs 2"), a closed one, or a new one.

Routes (best available first):
  1. cc_peer.send(...)  - Claude Code's own session-to-session pipe, when
     sprite/cc_peer.py exists and the target is live. Arrives as a message
     from "GAYA sprite" inside that chat.
  2. New / closed session: vscode://anthropic.claude-code/open?session=..&prompt=..
     pre-fills the chat input (the extension only pre-fills, it never sends),
     then J presses Enter for you - or not, if you chose Draft.
  3. Open session, no pipe: J reveals the session, puts your text on the
     clipboard, pastes it into the focused chat input and presses Enter.
     It checks VS Code really is in front first; if not, the text stays on
     your clipboard and J tells you.
"""
import ctypes
import os
import time
import urllib.parse
from ctypes import wintypes

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QFont, QKeySequence, QShortcut
from PySide6.QtWidgets import (QApplication, QComboBox, QHBoxLayout, QLabel, QPlainTextEdit,
                               QPushButton, QVBoxLayout, QWidget)

from gaya_island import live_sessions
from sprite_ui import _focus_window, esc, ui_font

VK_RETURN, VK_CONTROL, VK_V = 0x0D, 0x11, 0x56
KEYUP = 0x0002

CSS = """
QWidget#card { background: rgba(8,8,10,248); border: 1px solid rgba(143,211,255,120); border-radius: 14px; }
QLabel { color: #e9ecf1; font-family: 'Space Grotesk'; font-size: 9pt; background: transparent; }
QLabel#title { font-family: 'Space Grotesk'; font-weight: 600; font-size: 11pt; }
QLabel#muted { color: #8c9098; font-size: 8.5pt; }
QComboBox { color: #e9ecf1; background: rgba(255,255,255,12); border: 1px solid rgba(255,255,255,26);
            border-radius: 9px; padding: 5px 10px; font-family: 'Space Grotesk'; font-size: 9pt; }
QComboBox QAbstractItemView { background: #121316; color: #e9ecf1; selection-background-color: rgba(143,211,255,60);
            border: 1px solid rgba(255,255,255,30); outline: none; }
QPlainTextEdit { color: #e9ecf1; background: rgba(255,255,255,8); border: 1px solid rgba(255,255,255,22);
            border-radius: 10px; padding: 8px; font-family: 'Space Grotesk'; font-size: 10pt; }
QPlainTextEdit:focus { border-color: rgba(143,211,255,160); }
QPushButton { color: #e9ecf1; background: rgba(255,255,255,12); border: 1px solid rgba(255,255,255,22);
              border-radius: 9px; padding: 6px 14px; font-family: 'Space Grotesk'; font-weight: 600; font-size: 9pt; }
QPushButton:hover { background: rgba(255,255,255,30); }
QPushButton#send { background: rgba(143,211,255,45); border-color: rgba(143,211,255,160); }
QPushButton#send:hover { background: rgba(143,211,255,90); }
"""


# ------------------------------------------------------------------ Windows input helpers
def foreground_title():
    u = ctypes.windll.user32
    h = u.GetForegroundWindow()
    n = u.GetWindowTextLengthW(h)
    buf = ctypes.create_unicode_buffer(n + 1)
    u.GetWindowTextW(h, buf, n + 1)
    return buf.value


def vscode_in_front():
    t = foreground_title().lower()
    return any(k in t for k in ("visual studio code", "antigravity", "code", "claude", "cursor"))


def set_clipboard_text(text):
    """Write the clipboard directly (CF_UNICODETEXT). Qt's clipboard renders
    lazily and VS Code's paste request can arrive while we're mid-flow."""
    k, u = ctypes.windll.kernel32, ctypes.windll.user32
    k.GlobalAlloc.restype = ctypes.c_void_p
    k.GlobalAlloc.argtypes = [ctypes.c_uint, ctypes.c_size_t]
    k.GlobalLock.restype = ctypes.c_void_p
    k.GlobalLock.argtypes = [ctypes.c_void_p]
    k.GlobalUnlock.argtypes = [ctypes.c_void_p]
    u.SetClipboardData.restype = ctypes.c_void_p
    u.SetClipboardData.argtypes = [ctypes.c_uint, ctypes.c_void_p]
    data = text.encode("utf-16-le") + b"\x00\x00"
    for _ in range(10):                                   # the clipboard can be briefly locked
        if u.OpenClipboard(None):
            break
        time.sleep(0.05)
    else:
        return False
    try:
        u.EmptyClipboard()
        h = k.GlobalAlloc(0x0042, len(data))            # GMEM_MOVEABLE | GMEM_ZEROINIT
        p = k.GlobalLock(h)
        ctypes.memmove(p, data, len(data))
        k.GlobalUnlock(h)
        u.SetClipboardData(13, h)                        # CF_UNICODETEXT; system owns h now
        return True
    finally:
        u.CloseClipboard()


def press(*vks, ctrl=False):
    u = ctypes.windll.user32
    if ctrl:
        u.keybd_event(VK_CONTROL, 0, 0, 0)
    for vk in vks:
        u.keybd_event(vk, 0, 0, 0)
        u.keybd_event(vk, 0, KEYUP, 0)
    if ctrl:
        u.keybd_event(VK_CONTROL, 0, KEYUP, 0)


# ------------------------------------------------------------------ delivery
def deliver(sprite, sid, text, submit=True, title="", route="auto", harness=None, project_path=""):
    """Get `text` into Antigravity or OpenCode (non-blocking background thread)."""
    text = text.strip()
    if not text:
        return
    if route == "draft":
        submit = False

    # Infer harness/path from sprite.sessions when called with only sid
    if not harness:
        if sid and str(sid).startswith("ses_"):
            harness = "opencode"
        else:
            for r in getattr(sprite, "sessions", []):
                if r.get("sid") == sid or r.get("id") == sid:
                    harness = r.get("harness", "antigravity")
                    project_path = project_path or r.get("cwd_full", "")
                    title = title or r.get("title", "")
                    break
    harness = (harness or "antigravity").lower()
    name = title or ("OpenCode" if harness == "opencode" else "Antigravity")

    import threading
    box = {}

    def work():
        try:
            import harness_sync
            box["res"] = harness_sync.dispatch(
                harness=harness,
                prompt=text,
                project_path=project_path,
                session_id=sid if sid and not str(sid).startswith("proj:") else None,
                title=title or None,
                submit=submit and route != "type",
            )
        except Exception as e:
            box["err"] = "%s: %s" % (type(e).__name__, str(e)[:120])

    threading.Thread(target=work, daemon=True).start()

    def poll(n=0):
        if "res" in box:
            res = box["res"]
            if res.get("ok"):
                sprite.sound.play("send")
                sprite.toast("approved", "Sent → %s" % name[:36], res.get("message", text[:80]))
            else:
                sprite.toast("broken", "Dispatch failed (%s)" % name[:28], str(res.get("error", ""))[:90])
        elif "err" in box or n > 60:
            sprite.toast("broken", "Couldn't reach %s" % name[:28], box.get("err", "timeout")[:90])
        else:
            QTimer.singleShot(100, lambda: poll(n + 1))

    poll()
    return


# ------------------------------------------------------------------ the composer window
class Composer(QWidget):
    """The one GAYA window that DOES take focus - you type in it."""

    def __init__(self, sprite):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
                         | Qt.NoDropShadowWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.sprite = sprite
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        self.card = QWidget(objectName="card")
        self.card.setStyleSheet(CSS)
        self.card.setFixedWidth(460)
        outer.addWidget(self.card)
        lay = QVBoxLayout(self.card)
        lay.setContentsMargins(14, 12, 14, 12)
        lay.setSpacing(8)
        top = QHBoxLayout()
        top.addWidget(QLabel("Tell J what to do", objectName="title"))
        top.addStretch(1)
        x = QPushButton("✕")
        x.setFont(ui_font(9, family="Segoe UI Symbol"))
        x.setFixedWidth(30)
        x.clicked.connect(self.hide)
        top.addWidget(x)
        lay.addLayout(top)
        self.target = QComboBox()
        self.target.setCursor(Qt.PointingHandCursor)
        lay.addWidget(self.target)
        self.box = QPlainTextEdit()
        self.box.setPlaceholderText("e.g. update the last two mockups and print them   (Ctrl+Enter to send)")
        self.box.setFixedHeight(96)
        lay.addWidget(self.box)
        row = QHBoxLayout()
        self.hint = QLabel("", objectName="muted")
        row.addWidget(self.hint, 1)
        draft = QPushButton("Draft")
        draft.setToolTip("Put it in the chat input but don't send")
        draft.clicked.connect(lambda: self._go("draft"))
        typed = QPushButton("Type as me")
        typed.setToolTip("Reveal the chat and type it in as you, then Enter")
        typed.clicked.connect(lambda: self._go("type"))
        send = QPushButton("Send", objectName="send")
        send.setToolTip("Open chat: delivered into Antigravity session as a message from Gaya\n"
                        "New / closed: opened with this as the first message")
        send.clicked.connect(lambda: self._go("auto"))
        for b in (draft, typed, send):
            b.setCursor(Qt.PointingHandCursor)
            row.addWidget(b)
        lay.addLayout(row)
        QShortcut(QKeySequence("Ctrl+Return"), self, activated=lambda: self._go("auto"))
        QShortcut(QKeySequence("Escape"), self, activated=self.hide)
        self.target.currentIndexChanged.connect(self._hint)

    def open(self, preselect_sid=None):
        self.target.clear()
        self.target.addItem("＋  New Antigravity session", {"harness": "antigravity", "sid": None, "path": r"d:\Ai_Tools\antigravity_ai"})
        self.target.addItem("＋  New OpenCode session", {"harness": "opencode", "sid": None, "path": r"D:\Ai_Tools\Open_code"})
        seen = set()
        try:
            import harness_sync
            for p in harness_sync.discover_projects()[:12]:
                h = "opencode" if p["harness"] == "opencode" else "antigravity"
                tag = "OC" if h == "opencode" else ("AGY+OC" if p["harness"] == "both" else "AGY")
                self.target.addItem("[%s] Project: %s" % (tag, p["name"][:34]),
                                    {"harness": h, "sid": None, "path": p.get("localPath", ""), "title": p["name"]})
        except Exception:
            pass
        for r in self.sprite.sessions:
            sid = r.get("sid")
            if not sid or sid in seen:
                continue
            seen.add(sid)
            htag = "OC" if r.get("harness") == "opencode" else "AGY"
            tag = {"working": "working", "waiting": "waiting", "idle": "open", "closed": "closed"}.get(r["status"], r["status"])
            self.target.addItem("[%s] %s · %s" % (htag, r["title"][:32], tag),
                                {"harness": r.get("harness", "antigravity"), "sid": sid, "path": r.get("cwd_full", ""), "title": r["title"]})
        if preselect_sid:
            for i in range(self.target.count()):
                d = self.target.itemData(i)
                if isinstance(d, dict) and d.get("sid") == preselect_sid:
                    self.target.setCurrentIndex(i)
                    break
        self._hint()
        self.show()
        self.raise_()
        self.activateWindow()
        u = ctypes.windll.user32
        u.keybd_event(0x12, 0, 0, 0)
        u.keybd_event(0x12, 0, KEYUP, 0)
        u.SetForegroundWindow(int(self.winId()))
        self.box.setFocus(Qt.ActiveWindowFocusReason)
        QTimer.singleShot(120, lambda: (self.activateWindow(), self.box.setFocus()))

    def _hint(self):
        d = self.target.currentData() or {}
        if isinstance(d, dict) and d.get("harness") == "opencode":
            self.hint.setText("Routes directly to OpenCode CLI")
        else:
            self.hint.setText("Routes to Antigravity (API or IDE)")

    def _go(self, route):
        text = self.box.toPlainText().strip()
        if not text:
            return
        d = self.target.currentData() or {}
        if isinstance(d, dict):
            sid, harness, path, title = d.get("sid"), d.get("harness", "antigravity"), d.get("path", ""), d.get("title", "")
        else:
            sid, harness, path, title = d, "antigravity", "", ""
        self.hide()
        self.box.clear()
        deliver(self.sprite, sid, text, submit=(route != "draft"), title=title, route=route, harness=harness, project_path=path)

import os
import sys
import time
import ctypes
import ctypes.wintypes
import subprocess
import win32process

HERE = os.path.dirname(os.path.abspath(__file__))
COUNCIL_DIR = os.path.normpath(os.path.join(HERE, "..", "council_of_gaya"))
COUNCIL_PORT = 4200


def _port_open(port, host="127.0.0.1", timeout=0.35):
    import socket
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def ensure_council_running():
    """Ensure Council of Gaya dashboard (port 4200) launches alongside Mini Gaya."""
    if _port_open(COUNCIL_PORT):
        print(f"Council of Gaya already live on http://localhost:{COUNCIL_PORT}")
        return True
    if not os.path.isdir(COUNCIL_DIR):
        print(f"Council directory missing: {COUNCIL_DIR}")
        return False
    log_dir = os.path.join(os.path.expanduser("~"), ".gaya", "logs")
    os.makedirs(log_dir, exist_ok=True)
    log_path = os.path.join(log_dir, "council.log")
    try:
        log_fh = open(log_path, "a", encoding="utf-8")
        subprocess.Popen(
            ["cmd.exe", "/c", "npm.cmd", "run", "start"],
            cwd=COUNCIL_DIR,
            stdout=log_fh,
            stderr=log_fh,
            stdin=subprocess.DEVNULL,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0) | getattr(subprocess, "DETACHED_PROCESS", 0),
        )
        print(f"Launched Council of Gaya on http://localhost:{COUNCIL_PORT} (log: {log_path})")
        return True
    except Exception as exc:
        print(f"Failed to launch Council of Gaya: {exc}")
        return False

def kill_existing():
    # Terminate any process occupying port 8767
    try:
        subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             "Get-NetTCPConnection -LocalPort 8767 -ErrorAction SilentlyContinue | ForEach-Object { Stop-Process -Id $_.OwningProcess -Force -ErrorAction SilentlyContinue }"],
            capture_output=True, timeout=5
        )
    except Exception:
        pass

def launch_on_default_desktop():
    ensure_council_running()
    kill_existing()
    time.sleep(0.5)

    # Locate pythonw executable
    py_dir = os.path.dirname(sys.executable)
    candidates = [
        os.path.join(py_dir, "pythonw.exe"),
        os.path.join(os.environ.get("LOCALAPPDATA", ""), r"Microsoft\WindowsApps\pythonw.exe"),
        "pythonw.exe"
    ]
    pythonw = "pythonw.exe"
    for c in candidates:
        if os.path.exists(c):
            pythonw = c
            break

    script = os.path.join(HERE, "mini_gaya.py")
    si = win32process.STARTUPINFO()
    si.lpDesktop = r"WinSta0\Default"

    cmd = f'"{pythonw}" "{script}"'
    pinfo = win32process.CreateProcess(
        None,
        cmd,
        None,
        None,
        False,
        0x00000008,  # DETACHED_PROCESS
        None,
        HERE,
        si
    )
    hProcess, hThread, pid, tid = pinfo
    print(f"Mini Gaya spawned with PID {pid} targeted to WinSta0\\Default")

    user32 = ctypes.windll.user32
    WNDENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.wintypes.HWND, ctypes.wintypes.LPARAM)

    # Verify window registration on the interactive desktop
    for attempt in range(12):
        time.sleep(0.5)
        hDesk = user32.OpenDesktopW("Default", 0, False, 0x01FF)
        if hDesk:
            hwnds = []
            def win_cb(h, lp):
                p = ctypes.wintypes.DWORD()
                user32.GetWindowThreadProcessId(h, ctypes.byref(p))
                if p.value == pid:
                    hwnds.append(h)
                return True
            user32.EnumDesktopWindows(hDesk, WNDENUMPROC(win_cb), 0)
            user32.CloseDesktop(hDesk)
            if hwnds:
                print(f"VERIFIED: Mini Gaya physical widget online with {len(hwnds)} windows on WinSta0\\Default!")
                return pid

    print(f"Mini Gaya spawned with PID {pid}. Desktop registration in progress.")
    return pid

if __name__ == "__main__":
    launch_on_default_desktop()

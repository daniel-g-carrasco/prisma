# SPDX-License-Identifier: GPL-3.0-or-later
"""Exercise the installer in a disposable folder. Real associations only on hosted CI."""

import argparse
import os
import subprocess
import sys
import time
import uuid
from pathlib import Path


def isolated_desktop():
    """Run this check on a temporary Win32 desktop without switching input to it."""
    import win32con
    import win32event
    import win32process
    import win32service

    name = "PrismaTest" + uuid.uuid4().hex
    desktop = win32service.CreateDesktop(name, 0, win32con.MAXIMUM_ALLOWED, None)
    startup = win32process.STARTUPINFO()
    startup.lpDesktop = name
    try:
        process, thread, _, _ = win32process.CreateProcess(
            None, subprocess.list2cmdline([sys.executable, *sys.argv, "--inside"]),
            None, None, False, 0, None, None, startup)
        thread.Close()
        win32event.WaitForSingleObject(process, win32event.INFINITE)
        return win32process.GetExitCodeProcess(process)
    finally:
        desktop.CloseDesktop()


def wait_for_model(process):
    import win32gui
    import win32process

    def inspect(hwnd, titles):
        if win32process.GetWindowThreadProcessId(hwnd)[1] == process.pid and win32gui.IsWindowVisible(hwnd):
            titles.append(win32gui.GetWindowText(hwnd))

    deadline = time.monotonic() + 60
    while process.poll() is None and time.monotonic() < deadline:
        titles = []
        win32gui.EnumWindows(inspect, titles)
        if any("Model A.ifc" in title for title in titles):
            return
        time.sleep(0.25)
    raise RuntimeError("The installed viewer did not show the model")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("installer", type=Path)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--hosted", action="store_true")
    parser.add_argument("--inside", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if not args.inside:
        raise SystemExit(isolated_desktop())
    if args.hosted:
        if os.environ.get("GITHUB_ACTIONS") != "true" or os.environ.get("RUNNER_ENVIRONMENT") != "github-hosted":
            parser.error("Use a disposable hosted runner for the production installer")
    elif args.installer.name != "prisma-prova.exe":
        parser.error("Local tests require the TestBuild installer")
    root = args.folder.absolute()
    root.mkdir()
    target = root / "Program Files" / "Prisma"
    exe = target / "Prisma.exe"
    profile = root / "profile"
    profile.mkdir()
    env = dict(os.environ, QT_QPA_PLATFORM="windows", QSG_RHI_PREFER_SOFTWARE_RENDERER="1",
               QML_DISABLE_DISK_CACHE="1", PRISMA_INSTANCE="off")
    for key in ("APPDATA", "LOCALAPPDATA", "XDG_STATE_HOME", "XDG_CACHE_HOME", "XDG_DATA_HOME",
                "XDG_CONFIG_HOME", "HOME", "USERPROFILE", "TEMP", "TMP"):
        path = profile / key
        path.mkdir()
        env[key] = str(path)
    env.pop("QT_QUICK_BACKEND", None)
    env.pop("PYTHONPATH", None)
    model = root / "Model A.ifc"
    subprocess.run([sys.executable, Path(__file__).resolve().parents[1] / "tests/ifc_sample.py", model], check=True)

    def install(name):
        subprocess.run([args.installer.resolve(), "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART",
                        "/CURRENTUSER", "/CLOSEAPPLICATIONS", "/NORESTARTAPPLICATIONS",
                        f"/DIR={target}", f"/LOG={root / name}"], env=env, cwd=root,
                       timeout=240, check=True)
        if not (exe.is_file() and (target / "unins000.exe").is_file()):
            raise RuntimeError("Incomplete installation")

    def verify():
        subprocess.run([exe, "--smoke-test", "--", model], cwd=root, env=env, check=True, timeout=90)

    install("clean.log")
    verify()
    print("Clean install and IFC import passed", flush=True)
    command = [exe, "--", model]
    if args.hosted:
        import winreg

        for ext in (".ifc", ".ifczip", ".ifcview", ".bcfzip"):
            with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, ext + r"\OpenWithProgids") as key:
                winreg.QueryValueEx(key, "Prisma.Document")
        association = winreg.QueryValue(winreg.HKEY_CLASSES_ROOT, r"Prisma.Document\shell\open\command")
        if association != f'"{exe}" -- "%1"':
            raise RuntimeError("Unexpected Open With command")
        command = association.replace("%1", str(model))
    process = subprocess.Popen(command, cwd=root, env=env)
    try:
        wait_for_model(process)
        (root / "window.txt").write_text(f"Model A.ifc in process {process.pid}", encoding="utf-8")
        print("Updating while running", process.pid, flush=True)
        install("update.log")
        process.wait(timeout=45)
    finally:
        if process.poll() is None:
            process.terminate()
            process.wait(timeout=15)
    verify()
    print("In-place update and IFC import passed", flush=True)


if __name__ == "__main__":
    main()

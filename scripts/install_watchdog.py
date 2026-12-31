# -*- coding: utf-8 -*-
"""将安装版守护脚本加入当前 Windows 用户的启动目录。"""
import os
from pathlib import Path


def install():
    watchdog = Path(__file__).resolve().with_name("watchdog_memocat.vbs")
    if not watchdog.is_file():
        raise FileNotFoundError(watchdog)
    startup = (Path(os.environ["APPDATA"]) / "Microsoft" / "Windows" /
               "Start Menu" / "Programs" / "Startup" / "突发备忘录小猫.vbs")
    startup.parent.mkdir(parents=True, exist_ok=True)
    command = f'Set ws = CreateObject("WScript.Shell")\nws.Run "wscript.exe ""{watchdog}""", 0, False\n'
    startup.write_text(command, encoding="utf-16")
    print("开机自启已更新", startup)


if __name__ == "__main__":
    if os.name != "nt":
        raise SystemExit("请在 Windows 上安装守护脚本")
    install()

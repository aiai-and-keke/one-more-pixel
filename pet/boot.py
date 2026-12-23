# 开机自己出来：在注册表「当前用户的启动项」里写一行，关掉就是把那一行删掉。右键「设置」里能开关，也可以双击 stop_autostart.bat 关。
import os, sys, winreg

import project

RUN = r"Software\Microsoft\Windows\CurrentVersion\Run"
ENTRY = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "main.pyw")


def python():          # 不带黑窗口的那个 Python
    w = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
    return w if os.path.exists(w) else sys.executable


def is_on():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN) as k:
            return bool(winreg.QueryValueEx(k, project.NAME)[0])
    except OSError:
        return False


def turn_on():
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, RUN) as k:
        winreg.SetValueEx(k, project.NAME, 0, winreg.REG_SZ, '"%s" -X utf8 "%s"' % (python(), ENTRY))


def turn_off():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN, 0, winreg.KEY_SET_VALUE) as k:
            winreg.DeleteValue(k, project.NAME)
    except FileNotFoundError:
        pass


if __name__ == "__main__":
    turn_off()
    print("好了，开机不会自己出来了。")

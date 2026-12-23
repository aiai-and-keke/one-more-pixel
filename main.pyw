# 从这里放它出来：双击 start.bat，或者 pythonw main.pyw
import os, sys

if sys.version_info < (3, 9):
    raise SystemExit("需要 Python 3.9 或更新的版本")
if sys.platform != "win32":
    raise SystemExit("只能在 Windows 10 / 11 上用")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from pet import app

app.main()

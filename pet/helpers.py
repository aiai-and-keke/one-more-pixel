# 后台任务：看看这会儿有谁在干活，写进 live，draw 照着画。两条来路，都没有也没关系：
#
# 1. Claude Code：hooks/install.py 装了钩子以后，hooks/on_event.py 把「在干嘛」写进 data/claude 里的小文件：
#      <会话>.json            {"mode": "work" / "think" / "", "act": 哪种活, "at": 什么时候}
#      <会话>.<编号>.agent     正在干活的子代理，一个一份
#      <会话>.<编号>.task      正在后台跑的命令，一个一份
# 2. Codex、Gemini：数一数正在跑的进程。只看程序的文件名，不读命令行，也不读任何对话。
import ctypes, glob, os, random, time
from ctypes import wintypes

from . import lines as L
from .state import TEST, data, live, read_json, st
from .talk import pop_hearts, say

FOLDER = data("claude")
PROGRAMS = {"codex.exe": "codex", "gemini.exe": "gemini", "agy.exe": "gemini"}
WORK_SEC, THINK_SEC, AGENT_SEC, TASK_SEC = 900, 300, 3600, 6 * 3600          # 这么久没动静就当它已经走了（程序被强行关掉时不会来说一声）


class _Entry(ctypes.Structure):
    _fields_ = [("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD), ("th32ProcessID", wintypes.DWORD), ("th32DefaultHeapID", ctypes.c_size_t),
                ("th32ModuleID", wintypes.DWORD), ("cntThreads", wintypes.DWORD), ("th32ParentProcessID", wintypes.DWORD),
                ("pcPriClassBase", wintypes.LONG), ("dwFlags", wintypes.DWORD), ("szExeFile", wintypes.WCHAR * 260)]


def processes():          # 正在跑的程序：[(编号, 爸爸的编号, 文件名)]
    k = ctypes.WinDLL("kernel32")
    k.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
    k.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
    k.Process32FirstW.argtypes = k.Process32NextW.argtypes = [wintypes.HANDLE, ctypes.POINTER(_Entry)]
    k.CloseHandle.argtypes = [wintypes.HANDLE]
    snap = k.CreateToolhelp32Snapshot(2, 0)
    if not snap or snap == wintypes.HANDLE(-1).value:
        return []
    out, e = [], _Entry()
    e.dwSize = ctypes.sizeof(e)
    ok = k.Process32FirstW(snap, ctypes.byref(e))
    while ok:
        out.append((e.th32ProcessID, e.th32ParentProcessID, e.szExeFile.lower()))
        ok = k.Process32NextW(snap, ctypes.byref(e))
    k.CloseHandle(snap)
    return out


def count(procs):          # 一个程序常常会再开几个自己，只数最外面那个
    kind = {pid: PROGRAMS[name] for pid, _, name in procs if name in PROGRAMS}
    n = {"codex": 0, "gemini": 0}
    for pid, dad, _ in procs:
        if pid in kind and kind.get(dad) != kind[pid]:
            n[kind[pid]] += 1
    return n


def claude(now):          # 读 data/claude
    out = {"mode": "", "act": "type", "agent": 0, "gear": 0}
    newest = 0
    for path in glob.glob(os.path.join(FOLDER, "*")):
        try:
            age = now - os.path.getmtime(path)
        except OSError:
            continue
        if path.endswith(".agent"):
            out["agent"] += age < AGENT_SEC
        elif path.endswith(".task"):
            out["gear"] += age < TASK_SEC
        elif path.endswith(".json"):
            v = read_json(path, {})
            at, mode = v.get("at") or 0, v.get("mode")
            if at > newest and mode in ("work", "think") and now - at < (WORK_SEC if mode == "work" else THINK_SEC):
                newest = at
                out.update(mode=mode, act=v.get("act") or "type")
        if age > 86400:
            try:
                os.remove(path)
            except OSError:
                pass
    return out


_next, _first = 0.0, True


def poll(now):          # 一秒一回；进程四秒数一回
    global _next, _first
    new = claude(now)
    if now >= _next and not TEST:
        _next = now + 4
        try:
            new.update(count(processes()))
        except Exception:
            pass
    if not _first and st["bub_t"] <= 0:          # 小帮手来了、走了，它说一声（刚放出来那一下不说）
        for k in ("agent", "gemini", "codex"):
            a, b = live[k], new.get(k, live[k])
            if a != b:
                say(L.HELPER_COME[k] if b > a else L.HELPER_GO[k], 2.6)
                pop_hearts(3 if b < a else 1)
                break
    live.update(new)
    _first = False


def work_say(now):          # 换了一种活干，偶尔说一句
    a = live["act"] if live["mode"] == "work" else ""
    if a and a != st["last_act"] and now > st["work_say"] and st["bub_t"] <= 0 and a in L.WORK:
        say(random.choice(L.WORK[a]), 2.2)
        st["work_say"] = now + 120
    st["last_act"] = a


def clear():          # 刚放出来：很久以前留下的不算数
    now = time.time()
    for path in glob.glob(os.path.join(FOLDER, "*")):
        try:
            if now - os.path.getmtime(path) > TASK_SEC:
                os.remove(path)
        except OSError:
            pass

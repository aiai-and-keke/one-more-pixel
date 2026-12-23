"""Claude Code 每做一件事就叫一下这个小脚本，它把「在干嘛」写进 data/claude，桌面上那只照着换道具。

只记这几样：哪种活（敲键盘、看书、写字……）、几个子代理、几条后台命令、什么时候。
对话、命令、文件名、文件内容一个字都不记，会话和任务的编号也只存成一串算出来的短码。
它什么都不打印、永远正常结束，不会影响 Claude Code。"""
import glob, hashlib, json, os, sys, time

FOLDER = os.path.join(os.environ.get("PET_DATA") or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data"), "claude")
ACTS = {"Edit": "write", "Write": "write", "MultiEdit": "write", "NotebookEdit": "write", "Read": "read", "Grep": "look", "Glob": "look",
        "WebFetch": "web", "WebSearch": "web", "Agent": "call", "Task": "call"}


def short(s):
    return hashlib.sha1(str(s).encode("utf-8")).hexdigest()[:12]


def path(*parts):
    return os.path.join(FOLDER, ".".join(parts))


def write(p, v=None):
    tmp = "%s.%d.tmp" % (p, os.getpid())
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(v or {}, f)
    os.replace(tmp, p)


def remove(p):
    try:
        os.remove(p)
    except OSError:
        pass


def main(d, now):
    event, sid, agent = d.get("hook_event_name"), short(d.get("session_id")), d.get("agent_id")
    os.makedirs(FOLDER, exist_ok=True)

    if event in ("SessionStart", "SessionEnd"):
        for p in glob.glob(path(sid, "*")):
            remove(p)
        return
    if event == "SubagentStop" and agent:
        remove(path(sid, short(agent), "agent"))
    elif agent:          # 子代理自己做的事：只记它还在
        write(path(sid, short(agent), "agent"))
    if event == "PostToolUse":
        task = d["tool_response"].get("backgroundTaskId") if isinstance(d.get("tool_response"), dict) else None
        if task:          # 刚放到后台去跑的命令
            write(path(sid, short(task), "task"))
    tasks = d.get("background_tasks")
    if event in ("Stop", "SubagentStop") and isinstance(tasks, list):          # 这时候会带上还在后台跑的清单：照它对一遍
        left = {path(sid, short(t.get("id")), "task") for t in tasks if isinstance(t, dict) and t.get("type") == "shell"}
        for p in glob.glob(path(sid, "*", "task")):
            if p not in left:
                remove(p)
        for p in left:
            write(p)
        if event == "Stop" and not any(isinstance(t, dict) and t.get("type") == "subagent" for t in tasks):
            for p in glob.glob(path(sid, "*", "agent")):
                remove(p)

    if agent:
        return
    v = {"at": now}
    if event == "PreToolUse":
        v.update(mode="work", act=ACTS.get(d.get("tool_name"), "type"))
    elif event in ("UserPromptSubmit", "PostToolUse"):
        v.update(mode="think")
    elif event == "Stop":
        v.update(mode="")
    else:
        return
    p = path(sid, "json")
    try:          # 几件事几乎同时来的时候，后写的不一定是后发生的：比已经写下的旧就算了
        with open(p, encoding="utf-8") as f:
            if json.load(f).get("at", 0) > now:
                return
    except (OSError, ValueError):
        pass
    write(p, v)


if __name__ == "__main__":
    start = time.time()
    try:
        main(json.loads(sys.stdin.buffer.read().decode("utf-8")), start)
    except Exception:
        pass

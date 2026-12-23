"""给 Claude Code 装上 / 拆掉钩子：
  python hooks/install.py             装上
  python hooks/install.py remove      拆干净
  python hooks/install.py status      看看装没装
后面加 --settings 路径 可以换一个设置文件（默认是你的 ~/.claude/settings.json）。

装之前先把原来的设置文件原样备份在旁边；只往里加，你自己的设置和别的钩子一样都不动。
拆的时候，设置文件要是装完以后没再改过，就把备份原样放回去，一个字节都不差；改过的话，只把我们加的那几条拿掉，别的留着。"""
import hashlib, json, os, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "on_event.py")
EVENTS = ("SessionStart", "UserPromptSubmit", "PreToolUse", "PostToolUse", "SubagentStart", "SubagentStop", "Stop", "SessionEnd")
MARK = "taskbar-pet-hook"          # 靠它认出哪几条是我们加的
# 脚本要是不在了（文件夹被挪走、删掉），就安安静静地结束，不报错
RUN = "import os,runpy,sys;p=sys.argv[1];os.path.isfile(p) and runpy.run_path(p,run_name='__main__')"


def entry(event):
    h = {"type": "command", "command": sys.executable, "args": ["-X", "utf8", "-c", RUN, SCRIPT, MARK], "timeout": 10}
    if event != "SessionEnd":          # 放到后台去跑，Claude Code 不用等它，它也拦不住任何事
        h["async"] = True
    return {"hooks": [h]}


def ours(h):
    return isinstance(h, dict) and isinstance(h.get("args"), list) and MARK in h["args"]


def digest(b):
    return hashlib.sha256(b).hexdigest()


def read(path):
    if not os.path.exists(path):
        return None
    with open(path, "rb") as f:
        return f.read()


def save(path, b):
    with open(path + ".pet-hook.tmp", "wb") as f:
        f.write(b)
    os.replace(path + ".pet-hook.tmp", path)


def parse(raw, path):
    try:
        v = json.loads(raw.decode("utf-8-sig")) if raw and raw.strip() else {}
        hooks = v.get("hooks", {}) if isinstance(v, dict) else None
        if not isinstance(hooks, dict) or not all(isinstance(x, list) for x in hooks.values()):
            raise ValueError("hooks 的样子不认得")
        return v
    except ValueError as e:
        raise SystemExit("%s 读不懂，先不动它：%s" % (path, e))


def dump(v, raw):          # 换行、缩进、开头的标记都照原来的
    text = raw.decode("utf-8-sig") if raw else ""
    line = next((x for x in text.splitlines()[1:] if x.strip()), "  ")
    out = json.dumps(v, ensure_ascii=False, indent=line[:len(line) - len(line.lstrip())] or 2) + ("\n" if not text or text.endswith("\n") else "")
    if "\r\n" in text:
        out = out.replace("\n", "\r\n")
    return (b"\xef\xbb\xbf" if raw and raw.startswith(b"\xef\xbb\xbf") else b"") + out.encode("utf-8")


def strip(v, keep=()):          # 只拿掉我们加的；拿空了的格子一起收掉，keep 是原来就空着的那几个，留着
    n = 0
    for event in list(v.get("hooks", {})):
        groups = []
        for g in v["hooks"][event]:
            hs = g.get("hooks") if isinstance(g, dict) else None
            if isinstance(hs, list) and any(map(ours, hs)):
                n += sum(map(ours, hs))
                g = dict(g, hooks=[h for h in hs if not ours(h)])
                if not g["hooks"]:
                    continue
            groups.append(g)
        if groups or not v["hooks"][event] or event in keep:
            v["hooks"][event] = groups
        else:
            del v["hooks"][event]
    if n and not v["hooks"] and "hooks" not in keep:
        del v["hooks"]
    return n


def install(path, note):
    raw = read(path)
    v = parse(raw, path)
    if strip(v):          # 装过了：先按拆的办法拆掉再装，不会越装越多
        remove(path, note, quiet=True)
        raw = read(path)
        v = parse(raw, path)
    backup = None
    if raw is not None:
        backup = "%s.pet-hook-backup-%s" % (path, time.strftime("%Y%m%d-%H%M%S"))
        save(backup, raw)
    keep = [e for e, groups in v.get("hooks", {}).items() if not groups] + (["hooks"] if v.get("hooks") == {} else [])
    for event in EVENTS:
        v.setdefault("hooks", {}).setdefault(event, []).append(entry(event))
    out = dump(v, raw)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    save(note, json.dumps({"backup": backup, "installed": digest(out), "keep": keep}).encode("utf-8"))
    save(path, out)
    print("装好了：%s" % path)
    if backup:
        print("原来的设置备份在：%s" % backup)
    if v.get("disableAllHooks"):
        print("你的设置里写着 disableAllHooks，所有钩子都关着，它暂时看不到 Claude Code 在干嘛。")
    print("重新开一个 Claude Code 就生效。想拆掉：python hooks/install.py remove")


def remove(path, note, quiet=False):
    raw = read(path)
    if raw is None:
        return quiet or print("没有这个设置文件，不用拆：%s" % path)
    try:
        n = json.loads((read(note) or b"{}").decode("utf-8"))
    except ValueError:
        n = {}
    untouched = n.get("installed") == digest(raw)
    if untouched and n["backup"] is None:          # 原来就没有这个文件
        os.remove(path)
        how = "设置文件是装的时候新建的，一起收走了"
    elif untouched and read(n["backup"]) is not None:
        save(path, read(n["backup"]))
        os.remove(n["backup"])
        how = "设置文件原样放回去了"
    else:
        v = parse(raw, path)
        if not strip(v, n.get("keep", ())):
            return quiet or print("没装着，不用拆。")
        save(path, dump(v, raw))
        how = "只拿掉了我们加的，你后来改的都留着"
        if n.get("backup"):
            how += "；装之前的备份还在：%s" % n["backup"]
    if os.path.exists(note):
        os.remove(note)
    if not quiet:
        print("拆干净了，%s。" % how)


def main(a):
    path = os.path.join(os.environ.get("CLAUDE_CONFIG_DIR") or os.path.expanduser("~/.claude"), "settings.json")
    if "--settings" in a:
        i = a.index("--settings")
        if i + 1 >= len(a):
            raise SystemExit(__doc__)
        path = a[i + 1]
        a = a[:i] + a[i + 2:]
    path = os.path.realpath(path)          # 设置文件是个链接的话，改它真正指着的那个
    note = path + ".pet-hook-note"
    if a in ([], ["install"]):
        install(path, note)
    elif a == ["remove"]:
        remove(path, note)
    elif a == ["status"]:
        print("装着" if strip(parse(read(path), path)) else "没装")
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])

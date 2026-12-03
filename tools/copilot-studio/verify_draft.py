#!/usr/bin/env python3
"""Check that the agent's Build page holds the given Instructions text and the newmont-brand skill, and print the
model setting. Usage: python3 verify_draft.py <instructions.txt> [agent id]. Exit 1 when either does not match."""
import json, os, re, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
ENV = "https://copilotstudio.microsoft.com/environments/Default-a12924b0-f5f1-41a0-b960-ea4369327201/agents/"


def pw(*a):
    return subprocess.run([os.path.join(HERE, "pw"), *a], capture_output=True, text=True, timeout=300).stdout


def main():
    src = open(sys.argv[1], encoding="utf-8").read()
    build = ENV + (sys.argv[2] if len(sys.argv) > 2 else "67f5c22e-3661-4121-ac7a-433f407e8ba7") + "/build"
    for _ in range(3):
        pw("goto", build); time.sleep(20)
        snap = pw("snap")
        if "Agent instructions" in snap:
            break
    live = pw("eval", "document.querySelector('[role=textbox][aria-label=\"Agent instructions\"]').innerText")
    try:
        live = json.loads(live)
    except Exception:
        pass
    z = lambda s: re.sub(r"[\s​‌‍﻿]+", "", s)
    ok_text, ok_skill = z(src) == z(live), "Remove skill newmont-brand" in snap
    i = snap.find("Model")
    print("instructions match:", ok_text, "| skill attached:", ok_skill)
    print("model area:", re.sub(r"\s+", " ", snap[i:i + 300]) if i >= 0 else "n/a")
    sys.exit(0 if ok_text and ok_skill else 1)


if __name__ == "__main__":
    main()

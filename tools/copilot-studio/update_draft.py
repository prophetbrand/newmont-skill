#!/usr/bin/env python3
"""Write the Instructions text into the agent's Build page and swap the skill zip, then verify after a reload.
Usage: python3 update_draft.py <instructions.txt> <skill.zip> [agent id]
The editor is not autosaved: lines are inserted with execCommand('insertText') and Enter, then Ctrl+S. Typing 8,000
characters as keystrokes scrambled the text once when the caret moved, hence the insert. Exit 2 when a sign-in page
is up (a person signs in by hand in the driver window), 1 when the result does not match."""
import json, re, subprocess, sys, time, os

HERE = os.path.dirname(os.path.abspath(__file__))
ENV = "https://copilotstudio.microsoft.com/environments/Default-a12924b0-f5f1-41a0-b960-ea4369327201/agents/"


def pw(*a):
    return subprocess.run([os.path.join(HERE, "pw"), *a], capture_output=True, text=True, timeout=300).stdout


def main():
    text_path, zip_path = sys.argv[1], sys.argv[2]
    aid = sys.argv[3] if len(sys.argv) > 3 else "67f5c22e-3661-4121-ac7a-433f407e8ba7"
    build = ENV + aid + "/build"
    pw("goto", build); time.sleep(20)
    snap = pw("snap")
    if "Agent instructions" not in snap and "Pick an account" in snap:
        pw("clickrole", "button", "Sign in with bpatel@prophet.com work or school account."); time.sleep(12)
        pw("goto", build); time.sleep(18); snap = pw("snap")
    if "Agent instructions" not in snap:
        print("NEEDS SIGN-IN" if re.search(r"Enter password|Pick an account", snap) else "BUILD PAGE NOT LOADED", pw("url")[:90])
        sys.exit(2)
    src = open(text_path, encoding="utf-8").read()
    pw("clickrole", "textbox", "Agent instructions"); time.sleep(1); pw("press", "Meta+a"); pw("press", "Delete"); time.sleep(1)
    for ln in src.split("\n"):
        if ln:
            pw("eval", "(function(){document.execCommand('insertText',false,%s);return 1})()" % json.dumps(ln))
        pw("press", "Enter")
    time.sleep(2); pw("press", "Meta+s"); time.sleep(8)
    pw("clickrole", "button", "Remove skill newmont-brand"); time.sleep(2); pw("clickrole", "button", "Delete"); time.sleep(5)
    for attempt in (1, 2):
        pw("clickrole", "button", "Add skill"); time.sleep(3); pw("clickrole", "menuitem", "Upload a skill"); time.sleep(4)
        pw("upload", "[role=dialog] input[type=file]", zip_path); time.sleep(35)
        if "Remove skill newmont-brand" in pw("snap"):
            break
        pw("press", "Escape"); time.sleep(2)
    pw("goto", build); time.sleep(15)
    live = pw("eval", "document.querySelector('[role=textbox][aria-label=\"Agent instructions\"]').innerText")
    try:
        live = json.loads(live)
    except Exception:
        pass
    z = lambda s: re.sub(r"[\s​‌‍﻿]+", "", s)
    ok_text, ok_skill = z(src) == z(live), "Remove skill newmont-brand" in pw("snap")
    print("instructions match:", ok_text, "| skill attached:", ok_skill)
    sys.exit(0 if ok_text and ok_skill else 1)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Ask the agent's Preview to list its skill folder and say whether Copilot unpacked the skill bundle.
Usage: python3 check_unpack.py [all|dv|es]. Exit 0 when the templates and scripts are there, 1 when the folder holds
only the stub SKILL.md (name, description and a bic:bundle marker), 2 when the reply could not be read.
Copilot sometimes stores an upload it never unpacks; the same zip uploaded again usually unpacks. Run this after every
skill upload and before every publish."""
import os, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    out = tempfile.mkdtemp(prefix="unpack-")
    run = "run-%d" % int(time.time())
    subprocess.run([sys.executable, os.path.join(HERE, "runner.py"), "sandbox-unpack-check", which, run],
                   env=dict(os.environ, CS_SUITE_DIR=out), capture_output=True, text=True, timeout=1200)
    path = os.path.join(out, "sandbox-unpack-check", run, "transcript.txt")
    if not os.path.exists(path):
        print("no transcript at", path); sys.exit(2)
    text = open(path, encoding="utf-8").read()
    unpacked = "Template_Executive Summary" in text and "brand-values.json" in text
    stub = "bic:bundle" in text and not unpacked
    print("unpacked" if unpacked else "STUB: Copilot did not unpack the skill; upload the zip again" if stub
          else "unclear: read %s" % path)
    sys.exit(0 if unpacked else 1 if stub else 2)


if __name__ == "__main__":
    main()

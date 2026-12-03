---
tags: [copilot-smoke, diagnostic]
max_turns: 5
timeout_seconds: 300
allowed_tools: [Bash]
---

Diagnostic only, build nothing. Run this exact code and paste its full output in a code block, then stop:
import subprocess
print(subprocess.run("ls -la /app/skills/newmont-brand /app/skills/newmont-brand/brand-sources; head -c 300 /app/skills/newmont-brand/SKILL.md", shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True).stdout)

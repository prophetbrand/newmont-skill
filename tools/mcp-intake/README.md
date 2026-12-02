# Intake form as an MCP app

An MCP server with one tool, `ask_intake`, whose UI resource is an HTML intake form. When the Newmont Brand Agent stops to ask (missing figures, template, deck name), it calls the tool with the questions and the defaults; the Microsoft 365 Copilot app (and the Copilot Studio preview chat) renders the form in a sandboxed iframe; the person fills it in or presses "Just go with the defaults", and the answers arrive in the conversation as their next message (`ui/message`, role user). Teams and web chat do not render MCP apps, so the agent's text fallback (the numbered questions with defaults) stays in the Instructions.

Contract (MCP Apps, spec 2026-01-26; Microsoft Learn "Use MCP apps in Copilot Studio", ms.date 2026-11-16):

- `tools/list`: `ask_intake` carries `_meta.ui.resourceUri = ui://newmont-intake/intake.html`.
- `resources/read` of that URI returns `intake.html` with MIME type `text/html;profile=mcp-app`.
- The page talks JSON-RPC over `postMessage`: `ui/initialize`, `ui/notifications/initialized`, receives `ui/notifications/tool-input` (the questions) and `ui/notifications/tool-result` (`structuredContent` with the same), sends `ui/message` with the answers and `ui/notifications/size-changed`.
- No network calls and no external resources, so the host's default CSP needs no `_meta.ui.csp`.

## Run

```bash
cd tools/mcp-intake && npm install && npm test     # contract test against a local instance
PORT=8787 INTAKE_API_KEY=<secret> npm start          # Streamable HTTP, stateless, POST /mcp; GET /healthz
```

`INTAKE_API_KEY` is optional; when set, requests need `x-api-key: <secret>` or `Authorization: Bearer <secret>`.

`host-test.html` is a dev-only page that plays the host for the form: serve the folder (`python3 -m http.server 8799 --directory tools/mcp-intake`) and open it.

## Host it

Copilot Studio needs an HTTPS URL reachable from Microsoft's side. For a test, a quick tunnel to the local server works (`cloudflared tunnel --url http://localhost:8787` gives a `trycloudflare.com` URL with no account). For Newmont, host it where their other agent services live (an Azure Container App or App Service in their tenant), with the API key or an OAuth client credential that Studio's "Add MCP server" authentication step accepts.

## Wire it in Copilot Studio

1. Agent > Build > Tools > + > Model Context Protocol (MCP) (preview): name `Intake form`, Server URL `https://<host>/mcp`, authentication as configured.
2. The tool `ask_intake` appears under Tools. Leave its inputs on "dynamically fill".
3. The Instructions (STEP 4) tell the agent to call `ask_intake` whenever it stops to ask and the tool is available, and to list the questions in text otherwise.
4. Test in Preview: a thin brief ("a safety deck for Q3") should show the form; "Just go with the defaults" should lead to a build with placeholders.

Limits (preview): MCP apps render in Microsoft Copilot and the Studio preview only; the number of MCP servers per conversation and per agent is capped; `Action.Execute`-style cards are not involved here.

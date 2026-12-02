// Starts the server on a free port and checks the MCP contract: tools/list carries _meta.ui.resourceUri, resources/read
// returns the form with the MCP-app MIME type, tools/call returns the questions as structuredContent.
import { spawn } from "node:child_process";
import { Client } from "@modelcontextprotocol/sdk/client/index.js";
import { StreamableHTTPClientTransport } from "@modelcontextprotocol/sdk/client/streamableHttp.js";

const PORT = 8790 + Math.floor(Math.random() * 100);
const srv = spawn(process.execPath, ["server.mjs"], { env: { ...process.env, PORT: String(PORT) }, stdio: ["ignore", "pipe", "inherit"] });
await new Promise((ok) => srv.stdout.on("data", (d) => { if (String(d).includes("/mcp")) ok(); }));
let failures = 0;
const check = (name, cond, detail) => { console.log((cond ? "PASS " : "FAIL ") + name + (cond ? "" : ": " + detail)); if (!cond) failures++; };
try {
  const client = new Client({ name: "test", version: "0.0.0" });
  await client.connect(new StreamableHTTPClientTransport(new URL(`http://localhost:${PORT}/mcp`)));
  const tools = await client.listTools();
  const t = tools.tools.find((x) => x.name === "ask_intake");
  check("tools/list has ask_intake", !!t, JSON.stringify(tools));
  check("tool declares _meta.ui.resourceUri", t?._meta?.ui?.resourceUri === "ui://newmont-intake/intake.html", JSON.stringify(t?._meta));
  const res = await client.readResource({ uri: "ui://newmont-intake/intake.html" });
  const c = res.contents[0];
  check("resource MIME is text/html;profile=mcp-app", c?.mimeType === "text/html;profile=mcp-app", c?.mimeType);
  check("resource is an HTML5 document with the form script", typeof c?.text === "string" && c.text.startsWith("<!DOCTYPE html>") && c.text.includes("ui/message"), "");
  const call = await client.callTool({ name: "ask_intake", arguments: { questions: [{ label: "Deck name", default: "Newmont – Q3 2026 QBR" }, { label: "Figures", multiline: true }] } });
  check("tools/call returns text for the model", call.content?.[0]?.type === "text" && call.content[0].text.includes("Build nothing"), JSON.stringify(call.content));
  check("tools/call returns questions as structuredContent", call.structuredContent?.questions?.length === 2, JSON.stringify(call.structuredContent));
  await client.close();
} catch (e) {
  check("client round trip", false, String(e));
} finally {
  srv.kill();
}
console.log(failures ? `${failures} failure(s)` : "all checks passed");
process.exit(failures ? 1 : 0);

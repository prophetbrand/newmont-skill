// MCP server (Streamable HTTP, stateless) with one tool, ask_intake, whose UI resource is an MCP-app intake form.
// The agent calls ask_intake with the questions and defaults; the host renders intake.html in a sandboxed iframe
// (Microsoft 365 Copilot app and the Copilot Studio preview; not Teams); the form posts the answers back into the
// conversation as a user message (ui/message). Run: node server.mjs   (PORT, default 8787; optional INTAKE_API_KEY).
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";
import express from "express";
import { Server } from "@modelcontextprotocol/sdk/server/index.js";
import { StreamableHTTPServerTransport } from "@modelcontextprotocol/sdk/server/streamableHttp.js";
import { CallToolRequestSchema, ListResourcesRequestSchema, ListToolsRequestSchema, ReadResourceRequestSchema }
  from "@modelcontextprotocol/sdk/types.js";

const HERE = dirname(fileURLToPath(import.meta.url));
const HTML = readFileSync(join(HERE, "intake.html"), "utf8");
const UI_URI = "ui://newmont-intake/intake.html";
const MIME = "text/html;profile=mcp-app";
const PORT = Number(process.env.PORT || 8787);
const API_KEY = process.env.INTAKE_API_KEY || "";

const TOOL = {
  name: "ask_intake",
  description: "Show the person an intake form with the questions you need answered before building a deck, each with " +
    "the default you will use. Call it instead of listing questions in text whenever you stop to ask. The person's " +
    "answers come back as their next message ('My answers: 1. ...' or 'Just go with the defaults').",
  inputSchema: {
    type: "object",
    properties: {
      title: { type: "string", description: "Heading, default 'Before I build'" },
      lead: { type: "string", description: "One line above the questions" },
      questions: {
        type: "array", minItems: 1, maxItems: 6,
        items: {
          type: "object",
          properties: {
            label: { type: "string", description: "The question, content first" },
            default: { type: "string", description: "The default used on 'just go'" },
            options: { type: "array", items: { type: "string" }, description: "Fixed choices, if any" },
            multiline: { type: "boolean", description: "True for figures or lists" }
          },
          required: ["label"]
        }
      }
    },
    required: ["questions"]
  },
  _meta: { ui: { resourceUri: UI_URI, visibility: ["model", "app"] } }
};

function makeServer() {
  const server = new Server({ name: "newmont-intake", version: "0.1.0" }, { capabilities: { tools: {}, resources: {} } });
  server.setRequestHandler(ListToolsRequestSchema, async () => ({ tools: [TOOL] }));
  server.setRequestHandler(ListResourcesRequestSchema, async () => ({
    resources: [{ uri: UI_URI, name: "Intake form", mimeType: MIME }] }));
  server.setRequestHandler(ReadResourceRequestSchema, async (req) => {
    if (req.params.uri !== UI_URI) throw new Error("Unknown resource: " + req.params.uri);
    return { contents: [{ uri: UI_URI, mimeType: MIME, text: HTML, _meta: { ui: { prefersBorder: true } } }] };
  });
  server.setRequestHandler(CallToolRequestSchema, async (req) => {
    if (req.params.name !== "ask_intake") throw new Error("Unknown tool: " + req.params.name);
    const a = req.params.arguments || {};
    const qs = (a.questions || []).map((q, i) => `${i + 1}. ${q.label}${q.default ? ` (default: ${q.default})` : ""}`);
    return {
      content: [{ type: "text", text: "Intake form shown with " + qs.length + " question(s). Build nothing until the " +
        "person's answers arrive as their next message. If the form cannot be shown on this client, ask the same " +
        "questions in text:\n" + qs.join("\n") }],
      structuredContent: { title: a.title || "Before I build", lead: a.lead || "", questions: a.questions || [] }
    };
  });
  return server;
}

const app = express();
app.use(express.json({ limit: "1mb" }));
app.get("/healthz", (_req, res) => res.json({ ok: true, tool: TOOL.name }));
app.all("/mcp", async (req, res) => {
  if (API_KEY && req.get("x-api-key") !== API_KEY && req.get("authorization") !== "Bearer " + API_KEY) {
    return res.status(401).json({ error: "unauthorized" });
  }
  if (req.method === "GET" || req.method === "DELETE") return res.status(405).end();  // stateless: no SSE stream
  const transport = new StreamableHTTPServerTransport({ sessionIdGenerator: undefined });
  const server = makeServer();
  res.on("close", () => { transport.close(); server.close(); });
  await server.connect(transport);
  await transport.handleRequest(req, res, req.body);
});
app.listen(PORT, () => console.log(`newmont-intake MCP server on http://localhost:${PORT}/mcp` + (API_KEY ? " (api key set)" : "")));

#!/usr/bin/env node
// stdio entry: `npx pinveil-mcp` or `node src/index.js`. Logs go to stderr; stdout is the MCP channel.
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import { createServer } from "./server.js";

const server = createServer();
await server.connect(new StdioServerTransport());
process.stderr.write("pinveil-mcp ready (stdio)\n");

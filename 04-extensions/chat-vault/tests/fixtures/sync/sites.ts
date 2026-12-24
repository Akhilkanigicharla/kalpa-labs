// Small synthetic answers in the shapes the three sites' web apps get (research/sync-endpoints-2026-12-23.md). Made up
// for tests: no real person's data. A tiny stand-in "site" answers by path, so a whole sync can run without the network.
const iso = (s: number) => new Date(s * 1000).toISOString();

export const chatgptList = (ids: { id: string; at: number }[], total = ids.length) => ({
  items: ids.map((c) => ({ id: c.id, title: `Chat ${c.id}`, create_time: iso(c.at - 100), update_time: iso(c.at) })), total,
});
export const chatgptConv = (id: string, at: number) => ({
  title: `Chat ${id}`, create_time: at - 100, update_time: at, current_node: "n3",
  mapping: {
    root: { id: "root", parent: null, children: ["n1"], message: null },
    n1: { id: "n1", parent: "root", children: ["n2", "n2b"], message: { author: { role: "user" }, create_time: at - 90, content: { content_type: "text", parts: [`Question in ${id}`] } } },
    n2b: { id: "n2b", parent: "n1", children: [], message: { author: { role: "assistant" }, create_time: at - 85, content: { content_type: "text", parts: ["An older answer that was regenerated"] } } },
    n2: { id: "n2", parent: "n1", children: ["n3"], message: { author: { role: "assistant" }, create_time: at - 80, content: { content_type: "text", parts: ["The answer shown"] } } },
    n3: { id: "n3", parent: "n2", children: [], message: { author: { role: "tool" }, create_time: at - 70, content: { content_type: "text", parts: ["tool output, not kept"] } } },
  },
});

export const claudeOrgs = [{ uuid: "org-api", capabilities: ["api"] }, { uuid: "org-1", capabilities: ["chat", "claude_pro"] }];
export const claudeList = (ids: { id: string; at: number }[]) => ids.map((c) => ({ uuid: c.id, name: `Chat ${c.id}`, created_at: iso(c.at - 100), updated_at: iso(c.at) }));
export const claudeConv = (id: string, at: number) => ({
  uuid: id, name: `Chat ${id}`, created_at: iso(at - 100), updated_at: iso(at), current_leaf_message_uuid: "m3",
  chat_messages: [
    { uuid: "m1", parent_message_uuid: "00000000-0000-4000-8000-000000000000", sender: "human", created_at: iso(at - 90), text: "", content: [{ type: "text", text: `Hello from ${id}` }] },
    { uuid: "m2b", parent_message_uuid: "m1", sender: "assistant", created_at: iso(at - 85), text: "", content: [{ type: "text", text: "A newer answer on another branch" }] },
    { uuid: "m2", parent_message_uuid: "m1", sender: "assistant", created_at: iso(at - 80), text: "", content: [{ type: "thinking", thinking: "hidden" }, { type: "text", text: "Kept answer" }] },
    { uuid: "m3", parent_message_uuid: "m2", sender: "human", created_at: iso(at - 70), text: "Thanks", content: [] },
  ],
});

/** A batchexecute answer as the Gemini app gets it: the guard line, then length-prefixed JSON lines. */
export const batch = (rpcid: string, inner: unknown) => {
  const line = JSON.stringify([["wrb.fr", rpcid, JSON.stringify(inner), null, null, null, "generic"], ["di", 42]]);
  return `)]}'\n\n${line.length}\n${line}\n25\n[["e",4,null,null,123]]\n`;
};
export const geminiList = (ids: { id: string; at: number }[], next: string | null) => [null, next, ids.map((c) => [`c_${c.id}`, `Chat ${c.id}`, null, null, null, [c.at, 500_000_000]])];
export const geminiChat = (id: string, at: number) => [[
  [[`c_${id}`, "r_2"], null, [["Second question"]], [[["rc_x", ["draft not kept"]], ["rc_y", ["Second answer http://googleusercontent.com/image_generation_content/0"]]], null, null, "rc_y"], [at, 0]],
  [[`c_${id}`, "r_1"], null, [[`First question in ${id}`]], [[["rc_a", ["First answer"]]]], [at - 60, 0]],
]];
export const GEMINI_PAGE = `<html><script>window.WIZ_global_data = {"SNlM0e":"AT-token-123","cfb2h":"boq_assistant-bard-web-server_2026","FdrFJe":"-4242"};</script></html>`;

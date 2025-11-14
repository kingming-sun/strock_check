const API_BASE = "http://127.0.0.1:8000";

export interface AgentConfig {
  id: string;
  name: string;
  model: string;
  instructions: string;
  mcp_tools: McpTool[];
}

export interface McpTool {
  server_label: string;
  server_url: string;
  require_approval: "never" | "always";
}

export async function listAgents(): Promise<AgentConfig[]> {
  const res = await fetch(`${API_BASE}/admin/agents`);
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

export async function reloadAgents(config: Record<string, any>) {
  const res = await fetch(`${API_BASE}/admin/reload`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ config }),
  });
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}
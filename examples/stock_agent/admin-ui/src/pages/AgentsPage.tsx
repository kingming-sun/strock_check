import { useEffect, useState } from "react";
import { listAgents, reloadAgents, AgentConfig } from "../api/admin";
import { PlusIcon, SaveIcon, TrashIcon } from "lucide-react";

export default function AgentsPage() {
  const [agents, setAgents] = useState<AgentConfig[]>([]);
  const [editing, setEditing] = useState<AgentConfig | null>(null); // 正在编辑的 agent
  const [loading, setLoading] = useState(true);

  const fetchAgents = async () => {
    setLoading(true);
    const data = await listAgents();
    setAgents(data);
    setLoading(false);
  };

  useEffect(() => {
    fetchAgents();
  }, []);

  const handleSave = async () => {
    if (!editing) return;
    const newCfg: Record<string, any> = {};
    agents.forEach((a) => {
      if (a.id === editing.id) {
        newCfg[editing.id] = {
          name: editing.name,
          model: editing.model,
          instructions: editing.instructions,
          mcp_tools: editing.mcp_tools,
        };
      } else {
        newCfg[a.id] = {
          name: a.name,
          model: a.model,
          instructions: a.instructions,
          mcp_tools: a.mcp_tools,
        };
      }
    });
    await reloadAgents(newCfg);
    await fetchAgents();
    setEditing(null);
  };

  const handleAdd = () => {
    const id = "agent_" + Date.now();
    const empty: AgentConfig = {
      id,
      name: "New Agent",
      model: "deepseek-chat",
      instructions: "",
      mcp_tools: [],
    };
    setAgents([...agents, empty]);
    setEditing(empty);
  };

  const handleDelete = (id: string) => {
    const filtered = agents.filter((a) => a.id !== id);
    setAgents(filtered);
    setEditing((prev) => (prev?.id === id ? null : prev));
  };

  if (loading) return <div className="p-6 text-gray-500">加载中…</div>;

  return (
    <div className="p-6 max-w-5xl mx-auto">
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-bold text-gray-800">Agents 控制台</h1>
        <button
          onClick={handleAdd}
          className="inline-flex items-center gap-2 px-3 py-2 rounded bg-blue-600 text-white hover:bg-blue-700"
        >
          <PlusIcon className="w-4 h-4" />
          新增 Agent
        </button>
      </div>

      {/* 列表 */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-8">
        {agents.map((ag) => (
          <div
            key={ag.id}
            onClick={() => setEditing(ag)}
            className={`p-4 rounded border cursor-pointer transition ${
              editing?.id === ag.id ? "border-blue-500 bg-blue-50" : "border-gray-200 bg-white hover:shadow"
            }`}
          >
            <div className="flex items-center justify-between">
              <div>
                <div className="font-semibold text-gray-800">{ag.name}</div>
                <div className="text-sm text-gray-500">模型: {ag.model}</div>
                <div className="text-sm text-gray-500">MCP 工具: {ag.mcp_tools.length}</div>
              </div>
              <button
                onClick={(e) => {
                  e.stopPropagation();
                  handleDelete(ag.id);
                }}
                className="p-2 rounded hover:bg-red-100 text-red-600"
              >
                <TrashIcon className="w-4 h-4" />
              </button>
            </div>
          </div>
        ))}
      </div>

      {/* 编辑面板 */}
      {editing && (
        <div className="p-6 rounded bg-white border border-gray-200">
          <h2 className="text-lg font-semibold mb-4">编辑 Agent</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-4">
            <div>
              <label className="block text-sm font-medium mb-1">名称</label>
              <input
                className="w-full px-3 py-2 border rounded focus:outline-none focus:ring-2 focus:ring-blue-500"
                value={editing.name}
                onChange={(e) => setEditing({ ...editing, name: e.target.value })}
              />
            </div>
            <div>
              <label className="block text-sm font-medium mb-1">模型</label>
              <input
                className="w-full px-3 py-2 border rounded focus:outline-none focus:ring-2 focus:ring-blue-500"
                value={editing.model}
                onChange={(e) => setEditing({ ...editing, model: e.target.value })}
              />
            </div>
          </div>
          <div className="mb-4">
            <label className="block text-sm font-medium mb-1">Instructions</label>
            <textarea
              rows={5}
              className="w-full px-3 py-2 border rounded focus:outline-none focus:ring-2 focus:ring-blue-500"
              value={editing.instructions}
              onChange={(e) => setEditing({ ...editing, instructions: e.target.value })}
            />
          </div>

          {/* MCP Tools */}
          <div className="mb-4">
            <label className="block text-sm font-medium mb-2">MCP 工具</label>
            {editing.mcp_tools.map((t, idx) => (
              <div key={idx} className="mb-2 p-3 border rounded">
                <div className="grid grid-cols-1 md:grid-cols-3 gap-2">
                  <input
                    placeholder="server_label"
                    className="px-2 py-1 border rounded"
                    value={t.server_label}
                    onChange={(e) => {
                      const copy = [...editing.mcp_tools];
                      copy[idx].server_label = e.target.value;
                      setEditing({ ...editing, mcp_tools: copy });
                    }}
                  />
                  <input
                    placeholder="server_url"
                    className="px-2 py-1 border rounded"
                    value={t.server_url}
                    onChange={(e) => {
                      const copy = [...editing.mcp_tools];
                      copy[idx].server_url = e.target.value;
                      setEditing({ ...editing, mcp_tools: copy });
                    }}
                  />
                  <select
                    className="px-2 py-1 border rounded"
                    value={t.require_approval}
                    onChange={(e) => {
                      const copy = [...editing.mcp_tools];
                      copy[idx].require_approval = e.target.value as any;
                      setEditing({ ...editing, mcp_tools: copy });
                    }}
                  >
                    <option value="never">never</option>
                    <option value="always">always</option>
                  </select>
                </div>
              </div>
            ))}
            <button
              onClick={() =>
                setEditing({
                  ...editing,
                  mcp_tools: [
                    ...editing.mcp_tools,
                    { server_label: "", server_url: "", require_approval: "never" },
                  ],
                })
              }
              className="text-sm text-blue-600 hover:underline"
            >
              + 添加工具
            </button>
          </div>

          <div className="flex items-center gap-2">
            <button
              onClick={handleSave}
              className="inline-flex items-center gap-2 px-3 py-2 rounded bg-green-600 text-white hover:bg-green-700"
            >
              <SaveIcon className="w-4 h-4" />
              保存并生效
            </button>
            <button
              onClick={() => setEditing(null)}
              className="px-3 py-2 rounded border border-gray-300 hover:bg-gray-100"
            >
              取消
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
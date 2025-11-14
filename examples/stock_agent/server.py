from dataclasses import dataclass, field
from typing import Any, Optional, Dict, List
import os
import asyncio
import yaml
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from agents import Agent, Runner, HostedMCPTool, SQLiteSession, ModelSettings
try:
    from langsmith import Client as LangSmithClient
except Exception:
    LangSmithClient = None


@dataclass
class AnalysisOutput:
    ticker: str
    timeframe: str
    technical_summary: str
    indicators: dict[str, Any]
    news_summary: Optional[str]
    position_context: Optional[dict[str, Any]]
    advice: str
    risks: list[str]
    next_questions: list[str]


class AnalyzeRequest(BaseModel):
    ticker: str
    timeframe: Optional[str] = "daily"
    position_qty: Optional[float] = None
    position_avg_price: Optional[float] = None
    risk_level: Optional[str] = None
    session_id: Optional[str] = None


class ChatRequest(BaseModel):
    session_id: str
    message: str


# ========== 配置部分 ==========
CONFIG_FILE = Path(__file__).with_name("agents.yaml")


def load_agents_config() -> Dict[str, Any]:
    if not CONFIG_FILE.exists():
        # 首次运行时写入默认配置
        default = {
            "stock_analyst": {
                "name": "Stock Analyst",
                "model": "deepseek-chat",
                "instructions": (
                    "你是金融分析Agent。使用Alpha Vantage MCP获取指定股票的时间序列与技术指标，"
                    "结合用户持仓信息给出技术面与消息面综合分析、可执行的建议与风险提示。"
                    "返回严格的结构化输出，并适合前端展示。"
                ),
                "mcp_tools": [
                    {
                        "server_label": "alphavantage",
                        "server_url": "https://mcp.alphavantage.co/mcp?apikey={{ALPHAVANTAGE_API_KEY}}",
                        "require_approval": "never",
                    }
                ],
            }
        }
        save_agents_config(default)
    with CONFIG_FILE.open(encoding="utf-8") as f:
        return yaml.safe_load(f)


def save_agents_config(cfg: Dict[str, Any]):
    with CONFIG_FILE.open("w", encoding="utf-8") as f:
        yaml.safe_dump(cfg, f, allow_unicode=True, sort_keys=False)


def render_template_url(url: str) -> str:
    """把 {{ENV}} 模板替换成真实环境变量"""
    import re
    return re.sub(r"\{\{(\w+)\}\}", lambda m: os.getenv(m.group(1), ""), url)


# 全局 Agent 实例池
agents: Dict[str, Agent] = {}
sessions: Dict[str, SQLiteSession] = {}


def build_agent(agent_id: str, cfg: Dict[str, Any]) -> Agent:
    mcp_tools = []
    for t in cfg.get("mcp_tools", []):
        url = render_template_url(t["server_url"])
        mcp_tools.append(
            HostedMCPTool(
                tool_config={
                    "type": "mcp",
                    "server_label": t["server_label"],
                    "server_url": url,
                    "require_approval": t.get("require_approval", "never"),
                }
            )
        )
    return Agent(
        name=cfg["name"],
        instructions=cfg["instructions"],
        tools=mcp_tools,
        output_type=AnalysisOutput,
        model_settings=ModelSettings(model=cfg.get("model", "deepseek-chat")),
    )


def reload_agents():
    """热重载：重新读 YAML 并重建 Agent 池"""
    cfg = load_agents_config()
    agents.clear()
    for aid, item in cfg.items():
        agents[aid] = build_agent(aid, item)


# 启动时预加载
reload_agents()


# ========== FastAPI ==========
app = FastAPI(title="Stock Agent Admin", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------- 管理接口 ----------
class AdminAgentResp(BaseModel):
    id: str
    name: str
    model: str
    instructions: str
    mcp_tools: List[Dict[str, Any]]


class AdminReloadReq(BaseModel):
    config: Dict[str, Any]


@app.get("/admin/agents", response_model=List[AdminAgentResp])
def admin_list_agents():
    cfg = load_agents_config()
    return [
        AdminAgentResp(id=k, **v)
        for k, v in cfg.items()
    ]


@app.post("/admin/reload")
def admin_reload(req: AdminReloadReq):
    """接收完整 YAML 对象，落盘并重载"""
    try:
        save_agents_config(req.config)
        reload_agents()
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
    return {"status": "ok", "agent_count": len(agents)}


# ---------- 业务接口（保持不变，但 Agent 来源换成池） ----------
@app.post("/analyze")
async def analyze(req: AnalyzeRequest):
    alpha_key = os.getenv("ALPHAVANTAGE_API_KEY", "")
    if not alpha_key:
        raise HTTPException(status_code=400, detail="缺少ALPHAVANTAGE_API_KEY")
    agent = agents.get("stock_analyst")
    if agent is None:
        raise HTTPException(status_code=500, detail="Agent 未加载")
    sid = req.session_id or f"sess_{req.ticker}_{asyncio.get_event_loop().time()}"
    if sid not in sessions:
        sessions[sid] = SQLiteSession(sid)
    session = sessions[sid]
    position = {}
    if req.position_qty is not None:
        position["qty"] = req.position_qty
    if req.position_avg_price is not None:
        position["avg_price"] = req.position_avg_price
    if req.risk_level is not None:
        position["risk_level"] = req.risk_level
    prompt = (
        f"分析股票{req.ticker}，时间框架{req.timeframe}。"
        f"持仓信息:{position if position else '无' }。"
        "获取必要的行情与技术指标，结合消息面，输出结构化结论。"
    )
    try:
        result = await Runner.run(agent, prompt, session=session)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    if LangSmithClient is not None and os.getenv("LANGSMITH_API_KEY", ""):
        try:
            client = LangSmithClient()
            client.create_run(
                name="stock_analyze",
                inputs={"ticker": req.ticker, "timeframe": req.timeframe, "position": position},
                outputs={"output": str(result.final_output)},
            )
        except Exception:
            pass
    out = result.final_output
    return {
        "session_id": sid,
        "output": {
            "ticker": out.ticker,
            "timeframe": out.timeframe,
            "technical_summary": out.technical_summary,
            "indicators": out.indicators,
            "news_summary": out.news_summary,
            "position_context": out.position_context,
            "advice": out.advice,
            "risks": out.risks,
            "next_questions": out.next_questions,
        },
    }


@app.post("/chat")
async def chat(req: ChatRequest):
    alpha_key = os.getenv("ALPHAVANTAGE_API_KEY", "")
    if not alpha_key:
        raise HTTPException(status_code=400, detail="缺少ALPHAVANTAGE_API_KEY")
    agent = agents.get("stock_analyst")
    if agent is None:
        raise HTTPException(status_code=500, detail="Agent 未加载")
    sid = req.session_id
    if sid not in sessions:
        sessions[sid] = SQLiteSession(sid)
    session = sessions[sid]
    try:
        result = await Runner.run(agent, req.message, session=session)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    if LangSmithClient is not None and os.getenv("LANGSMITH_API_KEY", ""):
        try:
            client = LangSmithClient()
            client.create_run(
                name="stock_chat",
                inputs={"session_id": sid, "message": req.message},
                outputs={"output": str(result.final_output)},
            )
        except Exception:
            pass
    out = result.final_output
    return {
        "session_id": sid,
        "output": {
            "ticker": out.ticker,
            "timeframe": out.timeframe,
            "technical_summary": out.technical_summary,
            "indicators": out.indicators,
            "news_summary": out.news_summary,
            "position_context": out.position_context,
            "advice": out.advice,
            "risks": out.risks,
            "next_questions": out.next_questions,
        },
    }
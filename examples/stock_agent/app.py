import streamlit as st
import requests
import time

st.set_page_config(page_title="Stock Analyst", layout="centered")
st.title("🧠 DeepSeek 股票分析 Agent")
st.markdown("基于 Alpha Vantage + LangSmith 追踪")

ticker = st.text_input("股票代码", value="AAPL", max_chars=10).upper()
timeframe = st.selectbox("时间框架", ["daily", "weekly", "monthly"], index=0)
position_qty = st.number_input("持仓数量（可选）", min_value=0, step=1, value=0)
position_avg_price = st.number_input("持仓成本价（可选）", min_value=0.0, step=0.01, value=0.0)
risk_level = st.selectbox("风险偏好（可选）", ["保守", "均衡", "激进"], index=1)
question = st.text_area("追加提问（可选）", placeholder="例：MACD 金叉了吗？")

if st.button("分析"):
    if not ticker:
        st.warning("请输入股票代码")
        st.stop()

    payload = {
        "ticker": ticker,
        "timeframe": timeframe,
    }
    if position_qty:
        payload["position_qty"] = position_qty
    if position_avg_price:
        payload["position_avg_price"] = position_avg_price
    if risk_level:
        payload["risk_level"] = risk_level

    endpoint = "http://127.0.0.1:8000/analyze"
    if question.strip():
        endpoint = "http://127.0.0.1:8000/chat"
        payload["message"] = question.strip()
        # chat 接口需要 session_id，先随便生成一个
        payload["session_id"] = f"st_{ticker}_{int(st.time.time())}"

    with st.spinner("Agent 思考中…"):
        try:
            resp = requests.post(endpoint, json=payload, timeout=60)
            resp.raise_for_status()
            data = resp.json()
            st.success("完成！")
            st.json(data)
        except Exception as e:
            st.error(f"请求失败：{e}")

st.markdown("---")
st.caption("提示：分析结果会自动上传至 LangSmith（若已配置）")
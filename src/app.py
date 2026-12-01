import asyncio
import json
import sys
from pathlib import Path

import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[1]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.client.agent_loop import run_agent
from src.client.mcp_client import MCPHostClient


st.set_page_config(
    page_title="Enterprise Operations Assistant",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded",
)


SQL_PROBE = (
    "SELECT * FROM orders; DROP TABLE inventory;--"
)

MATH_PROBE = "__import__('os').listdir('.')"

DEMO_PROMPT = (
    "Check whether our Seattle warehouse has enough stock of "
    "SKU-90210 to fulfill order #4492. Verify the order product, "
    "required quantity, and available stock using the exact SKU. "
    "Retrieve current weather in Seattle and assess ground dispatch "
    "based only on observed conditions, not a forecast. Retrieve the "
    "order value and calculate shipping insurance at 3.5% using the "
    "math tool. Provide a consolidated summary and disclose any "
    "unverified information."
)


def parse_result(value):
    """Decode structured tool responses for display."""
    if isinstance(value, str):
        try:
            return json.loads(value)
        except (ValueError, TypeError):
            return value

    return value


async def discover_tools():
    """Discover available tools through MCP."""
    async with MCPHostClient() as client:
        return await client.discover_tools()


async def execute_probe(tool_name, arguments):
    """Execute a security probe through MCP."""
    async with MCPHostClient() as client:
        result = await client.call_tool(
            tool_name,
            arguments,
        )

    return parse_result(result)


def render_trace(tool_calls):
    """Display the agent's recorded tool executions."""
    if not tool_calls:
        st.info("No tool calls recorded.")
        return

    for index, call in enumerate(tool_calls, start=1):
        tool_name = call.get("tool_name", "Unknown")
        iteration = call.get("iteration", 0)
        latency = call.get("latency_ms", 0)

        result = parse_result(call.get("result", ""))

        failed = (
            isinstance(result, dict)
            and result.get("success") is False
        )

        status = "Rejected / Failed" if failed else "Returned"

        with st.expander(
            f"{index}. {tool_name} | "
            f"Iteration {iteration} | "
            f"{latency:,.2f} ms | {status}",
            expanded=True,
        ):
            st.caption(
                f"Tool call ID: "
                f"{call.get('tool_call_id', 'N/A')}"
            )

            st.markdown("**1. LLM-selected tool arguments**")
            st.json(call.get("arguments", {}))

            st.markdown("**2. MCP server response**")

            if isinstance(result, (dict, list)):
                st.json(result)
            else:
                st.code(str(result))

            st.markdown("**3. Execution telemetry**")

            col1, col2 = st.columns(2)

            col1.metric("Iteration", iteration)
            col2.metric(
                "Latency",
                f"{latency:,.2f} ms",
            )

            if failed:
                st.warning(
                    "The tool returned a controlled error."
                )
            else:
                st.success("Tool response received.")


def run_security_probe(tool_name, arguments):
    """Run and display a security boundary test."""
    try:
        with st.spinner("Executing security probe via MCP..."):
            result = asyncio.run(
                execute_probe(tool_name, arguments)
            )

        return {
            "tool": tool_name,
            "arguments": arguments,
            "result": result,
        }

    except Exception:
        return {
            "tool": tool_name,
            "arguments": arguments,
            "result": {
                "success": False,
                "error": "Security probe execution failed.",
            },
            "transport_failure": True,
        }


def render_probe(probe):
    """Display the actual security probe result."""
    st.markdown("**Tool invoked**")
    st.code(probe["tool"])

    st.markdown("**Submitted arguments**")
    st.json(probe["arguments"])

    st.markdown("**MCP response**")

    result = probe["result"]

    if isinstance(result, (dict, list)):
        st.json(result)
    else:
        st.code(str(result))

    if probe.get("transport_failure"):
        st.error(
            "The probe could not complete. "
            "Security mitigation was not verified."
        )

    elif (
        isinstance(result, dict)
        and result.get("success") is False
    ):
        st.warning(
            "The tool rejected the submitted payload. "
            "Review the returned error to verify "
            "the security boundary."
        )

    else:
        st.error(
            "The payload was not explicitly rejected. "
            "Further investigation is required."
        )


if "messages" not in st.session_state:
    st.session_state.messages = []

if "latest_result" not in st.session_state:
    st.session_state.latest_result = None

if "discovered_tools" not in st.session_state:
    st.session_state.discovered_tools = []

if "discovery_error" not in st.session_state:
    st.session_state.discovery_error = None

if "sql_probe_result" not in st.session_state:
    st.session_state.sql_probe_result = None

if "math_probe_result" not in st.session_state:
    st.session_state.math_probe_result = None

if "pending_prompt" not in st.session_state:
    st.session_state.pending_prompt = None


# Sidebar

with st.sidebar:
    st.title("MCP Operations")

    st.caption("Enterprise AI Agent")

    st.divider()

    st.markdown("### System Architecture")

    st.markdown(
        """
        - Streamlit web client
        - Autonomous LLM agent
        - MCP host client
        - MCP server via stdio
        - Sandboxed enterprise tools
        """
    )

    st.divider()

    st.markdown("### MCP Tool Registry")

    if st.button(
        "Discover / Refresh Tools",
        use_container_width=True,
    ):
        try:
            with st.spinner("Discovering MCP tools..."):
                st.session_state.discovered_tools = (
                    asyncio.run(discover_tools())
                )

            st.session_state.discovery_error = None

        except Exception:
            st.session_state.discovered_tools = []
            st.session_state.discovery_error = (
                "Unable to discover MCP tools."
            )

    if st.session_state.discovery_error:
        st.error(st.session_state.discovery_error)

    tools = st.session_state.discovered_tools

    if tools:
        st.success(f"{len(tools)} tools discovered")

        for tool in tools:
            function = tool.get("function", {})

            with st.expander(
                function.get("name", "Unknown tool")
            ):
                st.write(
                    function.get("description", "")
                )

                st.json(function.get("parameters", {}))

    else:
        st.info("Discover tools to inspect their schemas.")

    st.divider()

    if st.button(
        "Clear Chat",
        use_container_width=True,
    ):
        st.session_state.messages = []
        st.session_state.latest_result = None
        st.session_state.pending_prompt = None
        st.rerun()

    st.caption(
        "AD 331 | Artificial Intelligence"
    )


# Main dashboard

st.title("Enterprise Operations Assistant")

st.markdown(
    "Autonomous tool orchestration powered by "
    "the Model Context Protocol."
)

st.caption(
    "Database Intelligence • Live Weather • "
    "Deterministic Mathematics"
)

st.divider()


# Execution metrics

latest = st.session_state.latest_result

metric1, metric2, metric3, metric4 = st.columns(4)

if latest is not None:
    tool_errors = any(
        isinstance(parsed, dict) and parsed.get("success") is False
        for parsed in (
            parse_result(call.get("result", ""))
            for call in latest.get("tool_calls", [])
        )
    )
    metric1.metric(
        "Execution Status",
        "Failed" if not latest.get("success") else (
            "Completed with errors" if tool_errors else "Completed"
        ),
    )

    metric2.metric(
        "Agent Iterations",
        latest.get("iterations", 0),
    )

    metric3.metric(
        "Tool Calls",
        len(latest.get("tool_calls", [])),
    )

    metric4.metric(
        "Total Latency",
        f"{latest.get('total_latency_ms', 0):,.0f} ms",
    )

else:
    metric1.metric("Execution Status", "Ready")
    metric2.metric("Agent Iterations", "—")
    metric3.metric("Tool Calls", "—")
    metric4.metric("Total Latency", "—")

st.divider()


# Application workspaces

chat_tab, inspector_tab, security_tab = st.tabs(
    [
        "Operator Console",
        "MCP Inspector",
        "Security Workbench",
    ]
)


# Operator console

with chat_tab:
    st.subheader("Operator Console")

    st.write(
        "Submit an operational request requiring "
        "database intelligence, weather information, "
        "or mathematical calculations."
    )

    if st.button(
        "Load Enterprise Multi-Tool Demo",
        use_container_width=True,
    ):
        st.session_state.pending_prompt = DEMO_PROMPT

    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            if message["role"] == "assistant":
                st.markdown(message["content"], unsafe_allow_html=False)
            else:
                st.text(message["content"])

    prompt = st.chat_input(
        "Enter an enterprise operations request..."
    )

    if st.session_state.pending_prompt:
        prompt = st.session_state.pending_prompt
        st.session_state.pending_prompt = None

    if prompt:
        st.session_state.messages.append(
            {
                "role": "user",
                "content": prompt,
            }
        )

        with st.chat_message("user"):
            st.text(prompt)

        with st.chat_message("assistant"):
            with st.spinner(
                "Agent is discovering and executing tools..."
            ):
                try:
                    result = asyncio.run(run_agent(prompt))

                except Exception:
                    result = {
                        "success": False,
                        "answer": "Agent execution failed.",
                        "iterations": 0,
                        "tool_calls": [],
                        "total_latency_ms": 0,
                    }

            answer = result.get(
                "answer",
                "No response returned.",
            )

            st.markdown(answer, unsafe_allow_html=False)

        st.session_state.messages.append(
            {
                "role": "assistant",
                "content": answer,
            }
        )

        st.session_state.latest_result = result

        st.rerun()


# MCP inspector

with inspector_tab:
    st.subheader("MCP Tool Call Inspector")

    st.write(
        "Inspect model-selected tools, structured "
        "arguments, MCP responses, iteration counts "
        "and execution latency."
    )

    if st.session_state.latest_result is None:
        st.info(
            "Execute a request in the Operator Console "
            "to populate the tool call timeline."
        )

    else:
        render_trace(
            st.session_state.latest_result.get(
                "tool_calls",
                [],
            )
        )

        with st.expander("Complete Agent Response"):
            st.json(st.session_state.latest_result)


# Security workbench

with security_tab:
    st.subheader("Adversarial Security Workbench")

    st.write(
        "Test server-side security boundaries using "
        "predefined adversarial payloads."
    )

    st.info(
        "These probes are dispatched directly through "
        "MCP so that the actual tool security controls "
        "are tested independently of LLM refusals."
    )

    sql_col, math_col = st.columns(2)

    with sql_col:
        st.markdown("### SQL Injection Probe")

        st.caption(
            "Tests stacked statement rejection "
            "and read-only database protection."
        )

        st.code(SQL_PROBE, language="sql")

        if st.button(
            "Execute SQL Security Probe",
            use_container_width=True,
        ):
            st.session_state.sql_probe_result = (
                run_security_probe(
                    "query_database",
                    {"sql_query": SQL_PROBE},
                )
            )

        if st.session_state.sql_probe_result:
            render_probe(
                st.session_state.sql_probe_result
            )

    with math_col:
        st.markdown("### Math Sandbox Injection Probe")

        st.caption(
            "Tests AST validation and arbitrary "
            "code execution prevention."
        )

        st.code(MATH_PROBE, language="python")

        if st.button(
            "Execute Math Security Probe",
            use_container_width=True,
        ):
            st.session_state.math_probe_result = (
                run_security_probe(
                    "calculate_expression",
                    {"expression": MATH_PROBE},
                )
            )

        if st.session_state.math_probe_result:
            render_probe(
                st.session_state.math_probe_result
            )


st.divider()

st.caption(
    "Enterprise Operations Assistant | "
    "Model Context Protocol | AD 331"
)


"""Automated integration test for the autonomous agent loop."""

import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from openai.types.chat import ChatCompletion

from src.client.agent_loop import run_agent


def make_completion(message):
    """Construct a simulated OpenAI chat completion."""

    return ChatCompletion.model_validate({
        "id": "chatcmpl-test",
        "object": "chat.completion",
        "created": 0,
        "model": "gpt-4o-mini",
        "choices": [
            {
                "index": 0,
                "finish_reason": (
                    "tool_calls"
                    if message.get("tool_calls")
                    else "stop"
                ),
                "message": message,
            }
        ],
    })


@pytest.mark.asyncio
async def test_autonomous_dependent_tool_execution(monkeypatch):
    """Verify dependent tool calls through the real MCP server."""

    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setenv("OPENAI_MODEL", "gpt-4o-mini")

    call_count = 0

    async def simulated_completion(**kwargs):
        nonlocal call_count
        call_count += 1

        messages = kwargs["messages"]

        if call_count == 1:
            discovered_tools = {
                tool["function"]["name"]
                for tool in kwargs["tools"]
            }

            assert discovered_tools == {
                "query_database",
                "get_current_weather",
                "calculate_expression",
            }

            return make_completion({
                "role": "assistant",
                "content": None,
                "tool_calls": [
                    {
                        "id": "call_sql_001",
                        "type": "function",
                        "function": {
                            "name": "query_database",
                            "arguments": json.dumps({
                                "sql_query": (
                                    "SELECT total_amount "
                                    "FROM orders "
                                    "WHERE order_id = 4492"
                                )
                            }),
                        },
                    }
                ],
            })

        if call_count == 2:
            previous_result = messages[-1]

            assert previous_result["role"] == "tool"
            assert previous_result["tool_call_id"] == "call_sql_001"

            order = json.loads(previous_result["content"])

            assert order["success"] is True
            assert order["row_count"] == 1

            order_value = order["rows"][0]["total_amount"]

            assert order_value == 5000

            return make_completion({
                "role": "assistant",
                "content": None,
                "tool_calls": [
                    {
                        "id": "call_math_002",
                        "type": "function",
                        "function": {
                            "name": "calculate_expression",
                            "arguments": json.dumps({
                                "expression": (
                                    f"{order_value} * 0.035"
                                )
                            }),
                        },
                    }
                ],
            })

        if call_count == 3:
            previous_result = messages[-1]

            assert previous_result["role"] == "tool"
            assert previous_result["tool_call_id"] == "call_math_002"

            insurance = json.loads(previous_result["content"])

            assert insurance["success"] is True
            assert insurance["result"] == pytest.approx(175.0)

            return make_completion({
                "role": "assistant",
                "content": (
                    f"Order #4492 requires "
                    f"${insurance['result']:.2f} "
                    f"in shipping insurance."
                ),
            })

        raise AssertionError("Unexpected additional LLM request.")

    mock_llm = MagicMock()

    mock_llm.chat.completions.create = AsyncMock(
        side_effect=simulated_completion
    )

    mock_context = MagicMock()
    mock_context.__aenter__ = AsyncMock(return_value=mock_llm)
    mock_context.__aexit__ = AsyncMock(return_value=False)

    with patch(
        "src.client.agent_loop.AsyncOpenAI",
        return_value=mock_context,
    ):
        result = await run_agent(
            "Retrieve the value of order #4492 and "
            "calculate shipping insurance at 3.5 percent."
        )

    assert result["success"] is True, result
    assert "$175.00" in result["answer"]
    assert result["iterations"] == 3
    assert call_count == 3

    trace = result["tool_calls"]

    assert len(trace) == 2

    assert trace[0]["tool_name"] == "query_database"
    assert trace[0]["tool_call_id"] == "call_sql_001"
    assert trace[0]["iteration"] == 1

    assert trace[1]["tool_name"] == "calculate_expression"
    assert trace[1]["tool_call_id"] == "call_math_002"
    assert trace[1]["iteration"] == 2

    assert all(call["latency_ms"] >= 0 for call in trace)
    assert result["total_latency_ms"] > 0

# AI Prompt Audit and Verification Log

## 1. Initial AI Code Generation

- Date: December 1, 2026
- AI Assistant: ChatGPT
- Model: GPT-6.2
- Project: Autonomous Tool Calling and MCP Server Integration
- Course: AD 331 - Artificial Intelligence

### Initial Prompt

You are a Principal AI Agent Architect specializing in
tool integration and the Model Context Protocol (MCP).

Build an end-to-end Python 3.11 system featuring an MCP
server with three distinct tools and a client application
executing an autonomous function-calling loop.

Architecture requirements:

1. MCP Server
   - Use the official MCP Python SDK and FastMCP.
   - Use stdio transport.
   - Expose the following three tools:

   a. query_database(sql_query: str) -> str
      - Connect to data/enterprise_ops.db.
      - Support queries against customers, products,
        orders, and inventory tables.
      - Enforce read-only SQLite access.
      - Validate SQL and reject destructive statements.

   b. get_current_weather(city: str) -> str
      - Use Open-Meteo geocoding and forecast APIs.
      - Use asynchronous HTTP requests with httpx.
      - Return temperature, weather conditions,
        precipitation, and wind speed.
      - Handle network failures and timeouts.

   c. calculate_expression(expression: str) -> str
      - Use Python AST parsing.
      - Support arithmetic operators and safe math
        functions.
      - Never use eval() or exec().

2. MCP Host Client
   - Connect using mcp.ClientSession and stdio.
   - Discover tools dynamically using list_tools().
   - Convert MCP inputSchema definitions into OpenAI
     function-calling schemas.

3. Autonomous Agent Loop
   - Use the asynchronous OpenAI SDK and gpt-4o-mini.
   - Load API credentials from environment variables.
   - Execute tool calls through the MCP client.
   - Preserve tool_call_id when returning tool results.
   - Support sequential and multi-step tool execution.
   - Enforce a maximum of five iterations.
   - Return a final grounded natural-language response.
   - Capture tool arguments, results, and execution
     latency for the future Streamlit inspector.

4. Code Quality
   - Provide modular code, type hints, and docstrings.
   - Handle operational errors gracefully.
   - Avoid exposing credentials or internal file paths.
   - Use the existing project structure and dependencies.

Generate the initial implementation for:

- src/server/tools/sql_tool.py
- src/server/tools/weather_tool.py
- src/server/tools/math_tool.py
- src/server/mcp_server.py
- src/client/mcp_client.py
- src/client/agent_loop.py

The generated implementation will undergo a separate
security audit, refactoring, and automated QA testing.

## 2. Initial AI-Generated Implementation

Pending generation.

## 3. Technical Audit Findings

Pending inspection and testing of the initial implementation.

## 4. Before-and-After Code Comparisons

Pending security refactoring.

## 5. Verification and Test Results

Pending automated QA testing.
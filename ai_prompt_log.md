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





## Technical Audit 1 — SQL Tool Security

**Date:** December 1, 2026  
**Baseline commit:** `88f498f`  
**File reviewed:** `src/server/tools/sql_tool.py`

### Existing Security Controls

- Read-only SQLite connection using `mode=ro`.
- Asynchronous database access through `aiosqlite`.
- Basic SELECT prefix validation.
- Sanitized database error responses.

### Identified Weaknesses

1. **Insufficient SQL validation:** The baseline uses `startswith("select")` instead of AST-based validation.
2. **Stacked statements:** Multiple SQL statements pass the initial validation and are rejected only by the database driver.
3. **Unauthorized metadata access:** A query against `sqlite_master` successfully returned seven records.
4. **Unrestricted resource consumption:** The implementation uses `fetchall()` without a result limit or query execution budget.
5. **Unhandled serialization exception:** A query returning binary data caused an uncaught `TypeError`, terminating the test script and exposing local filesystem paths in the traceback.

### Baseline Test Evidence

| Test | Observed Result |
|---|---|
| Valid SELECT | Successfully returned one record |
| DROP TABLE | Rejected by prefix validation |
| SELECT followed by DROP TABLE | Rejected by database driver |
| Multiple SELECT statements | Rejected by database driver |
| Internal schema query | Successfully returned seven records |
| Binary data query | Unhandled serialization exception |

### Proposed Remediation

- Replace prefix validation with SQLGlot AST-based validation.
- Require exactly one permitted read-only SQL statement.
- Restrict database access to approved enterprise tables.
- Restrict permitted SQL functions.
- Introduce bounded result retrieval and a query execution budget.
- Handle serialization failures with sanitized error responses.
- Preserve the existing read-only SQLite connection as an independent defense layer.

### Engineering Rationale

The hardened implementation will apply defense in depth rather than relying solely on the database driver. Model-generated SQL must be treated as untrusted input and validated before execution. The baseline tests did not demonstrate successful destructive database operations, but they confirmed weaknesses in validation, access restrictions, and exception handling.




## Phase 4A — SQL Security Audit and Hardening

### Objective
Strengthen the SQL tool against unauthorized database access,
destructive queries, and resource exhaustion while preserving
legitimate enterprise queries.

### Baseline Findings
- Basic SELECT prefix validation was insufficient.
- Unauthorized access to SQLite metadata was possible.
- Unsupported binary results caused an unhandled serialization error.
- Explicit query execution and result size limits were missing.

### Security Improvements
- AST-based SQL validation using SQLGlot.
- Single-statement enforcement.
- Approved table and function allowlists.
- Read-only SQLite database connection.
- SQLite authorizer for database-level access control.
- Maximum query length of 5,000 characters.
- Maximum result size of 100 rows.
- Three-second query execution budget.
- Structured JSON error responses.

### AI-Assisted Debugging
Initial hardening passed all security tests but failed three
functional tests. AI-assisted diagnostics identified two issues:

1. SQLGlot classified logical operators as function expressions.
2. SQLite authorizer callbacks for certain table-level reads
   returned no database name.

Targeted corrections restored legitimate query functionality
without removing the existing security restrictions.

### Validation Results
- Security tests: 6/6 passed.
- Functional tests: 5/5 passed.
- Execution timeout test: passed in 3.01 seconds.
- Total manual tests: 12/12 passed.

### Evidence
- evidence/04A_SQL_Hardening_Security_and_Functional_Tests_Passed.png
- evidence/04A_SQL_Execution_Timeout_Test_Passed.png

### Reflection
The hardening process demonstrated the importance of layered
security controls and regression testing. Security restrictions
must prevent unauthorized operations without unnecessarily
blocking legitimate functionality. Passing these tests validates
the tested scenarios but does not establish complete security.






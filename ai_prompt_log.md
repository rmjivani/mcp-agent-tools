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




## Step 4B — Mathematical Expression Security Hardening

### Objective
Harden the mathematical expression evaluator against unsafe
operations, invalid numeric values, and resource exhaustion.

### Baseline Findings
The original AST-based evaluator passed 10 of 14 tests.
Four weaknesses were identified:

- Non-finite numeric inputs were accepted.
- Non-finite calculation results were accepted.
- Excessively large exponents were accepted.
- Oversized mathematical expressions were accepted.

### AI-Assisted Changes
ChatGPT assisted in strengthening the existing AST-based
evaluator while preserving its approved arithmetic operators,
mathematical functions, and constants.

The following security controls were implemented:

- Maximum expression length: 500 characters.
- Maximum AST node count: 100.
- Maximum AST depth: 25.
- Maximum exponent magnitude: 100.
- Maximum integer size: 1024 bits.
- Validation of real and finite numeric values.
- Preemptive rejection of oversized power results.
- Rejection of unauthorized functions and AST nodes.
- Structured JSON error responses.

### Human Verification
The implementation was tested locally using the VS Code
terminal and the project's uv-managed Python environment.

Results:

- Baseline tests before hardening: 10/14 passed.
- Security and functional tests after hardening: 14/14 passed.
- Additional resource limit tests: 6/6 passed.
- Total post-hardening tests: 20/20 passed.

The tests confirmed that legitimate mathematical operations
remain functional and that the tested unsafe expressions
are rejected.

### Evidence
- evidence/04B_Math_Baseline_Security_Audit.png
- evidence/04B_Math_Hardening_Security_and_Functional_Tests_Passed.png
- evidence/04B_Math_Resource_Limit_Tests_Passed.png

### Limitations
The tests demonstrate enforcement for the selected test
cases but do not constitute an exhaustive security audit.
The integer-size resource test specifically verified
preemptive rejection of an oversized power result.




## Step 4C — Weather Tool Hardening

### Objective
Improve the security, reliability, and resilience of the
external weather API integration.

### AI-Assisted Development
Used ChatGPT to audit the baseline weather tool, identify
security and reliability gaps, implement defensive controls,
and develop verification tests.

### Baseline Findings
The original weather tool sent unnecessary HTTP requests
for empty, whitespace-only, oversized, and malformed city
inputs.

Baseline validation tests passed: 1/5.

### Improvements Implemented
- City input validation and normalization.
- Maximum city input length of 100 characters.
- Maximum external text length of 150 characters.
- Rejection of prohibited control characters.
- Request timeout of 10 seconds.
- Total execution timeout of 45 seconds.
- Maximum of two retries with exponential backoff.
- Retry handling for HTTP 429, 500, 502, 503, and 504.
- External API response validation.
- Structured error responses.

### Verification Results
- Security and functional tests: 6/6 passed.
- Retry and failure-handling tests: 8/8 passed.
- Total timeout enforcement: 1/1 passed.
- Live API connectivity: 1/1 passed.
- Total: 16/16 passed.

The timeout test used a temporary two-second limit and
a simulated ten-second API delay. The operation terminated
after 2.00 seconds.

The live Open-Meteo API returned valid Seattle weather
data in 1.12 seconds without mocked responses.

### Reflection
Input validation prevents unnecessary external requests,
while bounded retries and execution timeouts improve
reliability without allowing indefinite execution.
Mocked tests provided controlled verification of failure
scenarios, while live API testing confirmed real-world
connectivity.

These tests demonstrate the implemented controls but do
not guarantee protection against every possible failure
or vulnerability.


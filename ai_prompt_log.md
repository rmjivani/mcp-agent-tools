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




## Phase 5: MCP Client and Autonomous Agent Hardening

### AI Assistance Summary

AI assistance was used to audit the baseline MCP client and autonomous agent, identify reliability and security weaknesses, implement defensive controls, and develop verification tests.

### MCP Client Improvements

- Configured a 15-second MCP session read timeout.
- Configured a 60-second tool execution timeout.
- Preserved dynamic tool discovery and schema conversion.
- Added handling for MCP protocol errors.
- Added handling for empty and whitespace-only tool responses.
- Added graceful handling of timeouts and unexpected execution failures.
- Verified successful MCP session cleanup.

### Autonomous Agent Improvements

- Enforced a maximum of 5 agent iterations.
- Enforced a maximum of 10 tool calls.
- Limited user prompts to 10,000 characters.
- Limited tool arguments to 10,000 characters.
- Configured a 30-second LLM request timeout.
- Enforced a 180-second overall agent timeout.
- Added user prompt and iteration limit validation.
- Restricted tool execution to permitted, discovered tools.
- Rejected malformed JSON and invalid argument structures.
- Added graceful handling of LLM and MCP failures.
- Preserved execution traces, tool call identifiers, and latency measurements.

### Verification Results

| Test | Result |
|---|---|
| MCP connection and dynamic tool discovery | PASS |
| MCP client failure handling | 5/5 PASS |
| MCP client timeout enforcement | PASS |
| Agent input validation | 9/9 PASS |
| Agent iteration limit enforcement | PASS |
| Agent tool call limit enforcement | PASS |
| Agent tool request validation | 6/6 PASS |
| Agent failure handling | 4/4 PASS |
| Agent overall timeout enforcement | PASS |
| Live end-to-end agent verification | PASS |

### Testing Observations and Corrections

- The agent correctly rejected a batch of tool calls that would have exceeded the configured tool call budget. Of 12 requested calls, 8 were executed and 4 were blocked.
- The initial tool call limit test contained an incorrect error-message assertion. The test was corrected without modifying the agent implementation.
- The initial live end-to-end test used exact floating-point equality. The mathematical tool returned 175.00000000000003 instead of 175.0 due to normal floating-point representation.
- The numerical assertion was corrected using math.isclose() with relative and absolute tolerances of 1e-9.
- The corrected live test passed without requiring changes to the application code.

### Live End-to-End Verification

- User request: Calculate 3.5 percent of 5000 using the mathematical calculation tool.
- Tool selected: calculate_expression
- Expression: 5000 * 0.035
- Expected result: 175
- Agent iterations: 2
- Tool calls: 1
- Tool execution latency: 4.84 ms
- Total execution latency: 2701.95 ms
- Mocked responses: No
- Final verification: PASS

### Human Verification

The developer executed the verification commands locally, inspected terminal outputs, confirmed the test results, and captured screenshot evidence. Temporary test configurations did not alter production timeout settings.

### Evidence

See the Phase 5 screenshots in the evidence/ directory.




## Phase 6 — Streamlit Interface and End-to-End Verification

### Objective
Implement an interactive enterprise operations interface for the autonomous
MCP agent, including dynamic tool discovery, structured tool-call inspection,
execution telemetry, and adversarial security testing.

### AI-Assisted Development
- Implemented a Streamlit interface with three functional tabs:
  - Operator Console
  - MCP Inspector
  - Security Workbench
- Implemented dynamic MCP tool discovery and schema inspection.
- Added structured visualization of tool arguments, server responses,
  tool-call IDs, iteration counts, and execution latency.
- Added direct MCP security probes to test server-side protections
  independently of LLM refusals.
- Improved agent instructions for database schema interpretation,
  exact SKU preservation, and evidence-based responses.
- Improved Markdown rendering and execution status reporting.

### Issues Identified and Resolved
- Live weather API requests initially timed out. The agent handled
  these failures gracefully without fabricating weather information.
- Subsequent live weather integration tests completed successfully.
- The LLM occasionally generated incorrect SQL by confusing SKU
  values with numeric product identifiers.
- Schema guidance and explicit verification instructions improved
  query accuracy.
- Execution status terminology was revised to distinguish agent
  completion from individual tool success.

### Verification Results
- Dynamic MCP tool discovery: PASS (3 tools discovered).
- Enterprise multi-tool orchestration: PASS.
- Order #4492 quantity: 20 units.
- Seattle inventory for SKU-90210: 85 units.
- Order value: $5,000.
- Shipping insurance at 3.5%: $175.00.
- Live weather integration: PASS.
- Structured tool-call inspection: PASS.
- SQL stacked-statement injection rejection: PASS.
- Math sandbox injection rejection: PASS.
- Post-attack database recovery: PASS (85 units preserved).
- Post-attack mathematical tool recovery: PASS (25 * 4 = 100).

### Limitations
- External weather API availability is network-dependent.
- LLM-generated SQL may require explicit schema guidance.
- Successful agent completion does not guarantee that every
  individual tool call succeeded.
- Minor mathematical notation rendering inconsistencies remain.
- Security probes verify the tested attack scenarios rather than
  establishing comprehensive security guarantees.

### Evidence
Phase 6 screenshots are stored in the evidence/ directory and
document successful orchestration, controlled failures, security
probe rejection, and post-attack recovery.




## Phase 7 — Automated Testing and Regression Verification

### AI Assistance Requested
- Develop automated tests for SQL, mathematical, and weather tool functionality.
- Develop adversarial security tests to verify input validation, unauthorized operation rejection, resource limits, and post-attack recovery.
- Develop MCP client integration tests using actual stdio transport.
- Configure pytest and pytest-asyncio for repeatable asynchronous testing.
- Execute and verify the complete regression test suite.

### Implementation and Verification
- Implemented 11 server tool functionality tests in `tests/test_server_tools.py`.
- Implemented 27 adversarial security and recovery tests in `tests/test_security.py`.
- Implemented 11 MCP client integration tests in `tests/test_mcp_client.py`.
- Verified dynamic tool discovery, OpenAI-compatible schema conversion, connection lifecycle management, dependent tool execution, controlled error handling, and post-attack recovery.
- Used mocked external weather responses for deterministic automated functionality testing while retaining separate evidence of successful live weather integration.
- Executed each test suite individually before running the complete regression suite.

### Results
- Server tool functionality: 11/11 passed.
- Adversarial security: 27/27 passed.
- MCP client integration: 11/11 passed.
- Complete regression suite: 49/49 passed in 3.84 seconds.
- Overall pass rate: 100%.

### Design Decisions and Limitations
- MCP integration tests use actual client-server communication through stdio rather than a mocked MCP server.
- Live LLM and external weather API requests are excluded from the automated regression suite to avoid nondeterministic behavior, network dependencies, and unnecessary API costs.
- Successful security tests demonstrate protection against the tested adversarial inputs but do not establish immunity against every possible attack.

### Evidence
- `evidence/07_Pytest_Complete_Regression_All_49_Passed.png`
- `evidence/07_Pytest_Security_All_Passed.png`
- `evidence/07_Pytest_MCP_Client_Integration_All_Passed.png`
- Individual server tool functionality test evidence.


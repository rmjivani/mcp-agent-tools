
# Enterprise Operations Assistant

**AD 331 — Artificial Intelligence**
**Assignment:** Autonomous Tool Calling & Model Context Protocol (MCP) Server Integration
**Author:** Rizwan Jivani

## 1. Project Overview

The Enterprise Operations Assistant is a tool-augmented AI application that autonomously coordinates database queries, live weather retrieval, and deterministic mathematical calculations through the Model Context Protocol (MCP).

The application demonstrates how a large language model can interact with external systems while maintaining explicit security boundaries, structured tool execution, and observable execution telemetry.

Rather than relying on the language model's internal knowledge for operational decisions, the application retrieves information from external tools and synthesizes a grounded response.

### Key Features

- Autonomous multi-step LLM function calling
- Dynamic MCP tool discovery and schema translation
- Standard I/O (stdio) client-server communication
- Read-only SQLite database access
- Live weather retrieval through Open-Meteo
- Deterministic AST-based mathematical evaluation
- Zero-trust input validation and execution boundaries
- Interactive Streamlit operations dashboard
- MCP tool inspection and execution telemetry
- Adversarial security testing workbench
- Automated regression test suite with 49 passing tests

## 2. System Architecture

```mermaid
flowchart TD
    U[Enterprise Operator] --> UI[Streamlit Web Interface]
    UI --> A[Autonomous Agent Loop]
    A <-->|Prompts, tool schemas, tool results| LLM[OpenAI LLM]
    A <--> C[MCP Host Client]
    C <-->|JSON-RPC over stdio| S[FastMCP Server]
    S --> SQL[Secure SQL Tool]
    S --> W[Weather Tool]
    S --> M[Math Evaluator]
    SQL --> DB[(SQLite Database)]
    W --> API[Open-Meteo REST APIs]
    M --> AST[Restricted Python AST]
    UI --> P[Security Workbench]
    P --> C
```

The architecture separates probabilistic language model reasoning from deterministic tool execution.

The LLM selects tools and generates arguments, but the MCP server independently validates and executes those arguments. Model-generated requests are treated as untrusted input.

### Function-Calling Lifecycle

```mermaid
sequenceDiagram
    actor User
    participant UI as Streamlit
    participant Agent as Agent Loop
    participant LLM as OpenAI API
    participant Client as MCP Host Client
    participant Server as FastMCP Server

    User->>UI: Submit operational request
    UI->>Agent: Forward request
    Agent->>Client: Discover available tools
    Client->>Server: list_tools()
    Server-->>Client: Tool definitions and schemas
    Client-->>Agent: OpenAI-compatible schemas
    Agent->>LLM: Messages and tool definitions

    loop Until final response or execution limit
        LLM-->>Agent: Tool calls and arguments
        Agent->>Agent: Validate tool request
        Agent->>Client: Dispatch validated invocation
        Client->>Server: call_tool()
        Server->>Server: Validate and execute
        Server-->>Client: Structured tool response
        Client-->>Agent: Tool result
        Agent->>LLM: Tool message with matching tool_call_id
    end

    LLM-->>Agent: Final grounded response
    Agent-->>UI: Response and execution telemetry
    UI-->>User: Operational summary
```

## 3. Technology Stack

| Component | Technology |
|---|---|
| Programming language | Python 3.11 |
| Dependency management | uv |
| MCP server | FastMCP / Official Python MCP SDK |
| MCP transport | stdio |
| Foundation model provider | OpenAI |
| Default foundation model | gpt-4o-mini |
| Database | SQLite |
| SQL validation | SQLGlot |
| Mathematical evaluation | Python AST |
| HTTP client | HTTPX |
| Weather provider | Open-Meteo |
| Web interface | Streamlit |
| Automated testing | pytest / pytest-asyncio |
| Version control | Git |

## 4. Repository Structure

```text
mcp-agent-tools/
├── .env.example
├── .gitignore
├── .python-version
├── README.md
├── ai_prompt_log.md
├── pyproject.toml
├── uv.lock
├── data/
│   ├── enterprise_ops.db
│   └── seed_database.py
├── evidence/
│   └── Implementation and verification screenshots
├── src/
│   ├── __init__.py
│   ├── app.py
│   ├── mcp_agent_tools/
│   │   └── __init__.py
│   ├── client/
│   │   ├── __init__.py
│   │   ├── agent_loop.py
│   │   └── mcp_client.py
│   └── server/
│       ├── __init__.py
│       ├── mcp_server.py
│       └── tools/
│           ├── __init__.py
│           ├── sql_tool.py
│           ├── weather_tool.py
│           └── math_tool.py
└── tests/
    ├── __init__.py
    ├── test_server_tools.py
    ├── test_security.py
    └── test_mcp_client.py
```

## 5. Installation and Configuration

### Prerequisites

- Python 3.11 or later
- uv package manager
- Git
- An OpenAI API key
- Internet connectivity for live LLM and weather requests

### Install Dependencies

From the repository root:

```bash
uv sync
```

### Configure Environment Variables

Create a local environment configuration file:

```bash
cp .env.example .env
```

Edit `.env` and provide a valid OpenAI API key:

```dotenv
OPENAI_API_KEY=your_openai_key_here
OPENAI_MODEL=gpt-4o-mini
```

Open-Meteo does not require an API key for this implementation.

The `.env` file is excluded from version control. API credentials must never be committed to the repository.

### Initialize the Database

The repository includes a pre-seeded SQLite database.

To recreate the demonstration dataset, run:

```bash
uv run python data/seed_database.py
```

Note: The seed script resets the existing demonstration tables and recreates their contents.

## 6. Running the Application

### Launch the Streamlit Dashboard

```bash
uv run streamlit run src/app.py
```

Alternatively, use the project launcher:

```bash
uv run mcp-agent-tools
```

Open the local URL displayed in the terminal, typically:

```text
http://localhost:8501
```

The web application manages the MCP server as a local child process. A separate manually launched server is not required for normal dashboard operation.

### Run the MCP Server Independently

```bash
uv run python -m src.server.mcp_server
```

The standalone server communicates through stdio rather than exposing a browser-accessible HTTP endpoint.

### Execute the Automated Test Suite

```bash
uv run pytest -v
```

## 7. MCP Tool Registry

The host client discovers tools dynamically through the MCP `list_tools()` operation. MCP input schemas are translated into OpenAI-compatible function definitions.

### 7.1 SQL Database Query Tool

**Tool:** `query_database`

**Input:** `sql_query` (string)

Executes validated read-only SQL queries against the enterprise SQLite database.

Example:

```sql
SELECT i.stock_quantity
FROM inventory i
JOIN products p
    ON i.product_id = p.product_id
WHERE p.sku = 'SKU-90210'
    AND i.warehouse_city = 'Seattle';
```

Expected stock quantity: `85`

The tool returns structured query results, row counts, truncation information, or controlled error responses.

### 7.2 Live Weather Tool

**Tool:** `get_current_weather`

**Input:** `city` (string)

Uses Open-Meteo geocoding and weather APIs to retrieve current meteorological conditions.

Example input:

```json
{
  "city": "Seattle"
}
```

The response includes location information, temperature, weather conditions, precipitation, wind speed, and observation time.

Live weather values vary between executions.

### 7.3 Safe Mathematical Evaluator

**Tool:** `calculate_expression`

**Input:** `expression` (string)

Evaluates supported arithmetic expressions using a restricted Python Abstract Syntax Tree.

Example input:

```json
{
  "expression": "5000 * 0.035"
}
```

Expected result: `175.00`, when formatted as currency.

The evaluator does not use Python's built-in `eval()` or `exec()` functions.

## 8. Database Design

The demonstration database contains 55 fictional records distributed across four relational tables.

| Table | Records | Purpose |
|---|---:|---|
| customers | 10 | Enterprise customer information |
| products | 10 | Product catalog and pricing |
| orders | 15 | Customer orders and order values |
| inventory | 20 | Warehouse stock quantities |
| Total | 55 | |

```mermaid
erDiagram
    CUSTOMERS ||--o{ ORDERS : places
    PRODUCTS ||--o{ ORDERS : referenced_by
    PRODUCTS ||--o{ INVENTORY : stocked_in

    CUSTOMERS {
        int customer_id PK
        string name
        string email
        string city
    }

    PRODUCTS {
        int product_id PK
        string sku
        string name
        float unit_price
    }

    ORDERS {
        int order_id PK
        int customer_id FK
        int product_id FK
        int quantity
        float total_amount
        string status
    }

    INVENTORY {
        int inventory_id PK
        int product_id FK
        string warehouse_city
        int stock_quantity
    }
```

Inventory is distributed between Seattle and Portland warehouses.

All customer and operational records are fictional and intended exclusively for educational demonstration.

## 9. Zero-Trust Security Architecture

Security controls are enforced independently of the language model. A model's willingness to invoke a tool does not establish authorization to execute arbitrary operations.

### SQL Security

- SQL syntax-tree validation using SQLGlot
- Read-only SQLite connection
- Single-statement enforcement
- Authorized table and function restrictions
- Rejection of destructive DDL and DML operations
- Query length restrictions
- Result row limits
- Execution timeout enforcement
- Controlled error responses

### Mathematical Sandbox

- Restricted Python AST evaluation
- Explicit operator and mathematical function allowlists
- Rejection of unauthorized function calls
- Rejection of arbitrary imports and attribute access
- Expression length restrictions
- AST node count and depth limits
- Exponent and integer size restrictions
- Controlled arithmetic error handling

### Weather API Security

- City input validation and normalization
- Fixed external API endpoints
- Structured response handling
- Bounded retry behavior
- Request and total execution timeouts
- Graceful handling of invalid locations and network failures

### MCP Client and Agent Security

- Dynamic tool discovery
- Validation of tool names and arguments
- Structured error propagation
- Matching tool_call_id reconciliation
- Bounded agent iterations and tool invocations
- LLM and MCP request timeouts
- Total agent execution timeout
- Controlled handling of operational failures

### Execution Boundaries

| Control | Configured limit |
|---|---:|
| Maximum agent iterations | 5 |
| Maximum tool calls | 10 |
| Maximum prompt length | 10,000 characters |
| Maximum argument length | 10,000 characters |
| LLM request timeout | 30 seconds |
| Total agent timeout | 180 seconds |
| MCP session timeout | 15 seconds |
| MCP tool timeout | 60 seconds |
| SQL query timeout | 3 seconds |
| Maximum SQL result rows | 100 |
| Maximum SQL query length | 5,000 characters |
| Weather request timeout | 10 seconds |
| Total weather timeout | 45 seconds |
| Maximum weather retries | 2 |
| Maximum math expression length | 500 characters |
| Maximum math AST nodes | 100 |
| Maximum math AST depth | 25 |
| Maximum exponent | 100 |
| Maximum integer size | 1,024 bits |

These controls provide defense in depth for the demonstrated application. They do not constitute a formal security certification.

## 10. Interactive Web Interface

The Streamlit dashboard provides three primary workspaces.

### Operator Console

Accepts natural-language operational requests and displays the final synthesized response.

The dashboard also reports:

- Execution status
- Agent iterations
- Number of tool calls
- Total execution latency

### MCP Inspector

Provides visibility into recorded tool executions, including:

- Tool name
- Tool call identifier
- LLM-selected arguments
- MCP server response
- Agent iteration
- Individual tool latency
- Execution or rejection status

The sidebar also exposes dynamically discovered tool descriptions and JSON schemas.

### Adversarial Security Workbench

Provides predefined SQL injection and mathematical sandbox probes.

These probes are dispatched directly through MCP, allowing server-side security controls to be tested independently of LLM refusals.

![Security workbench](evidence/06_UI_Security_Both_Injection_Probes_Rejected.png)

## 11. Enterprise Multi-Tool Demonstration

The dashboard includes a predefined demonstration scenario:

> Check whether our Seattle warehouse has enough stock of SKU-90210 to fulfill order #4492. Verify the order product, required quantity, and available stock using the exact SKU. Retrieve current weather in Seattle and assess ground dispatch based only on observed conditions, not a forecast. Retrieve the order value and calculate shipping insurance at 3.5% using the math tool. Provide a consolidated summary and disclose any unverified information.

### Expected Database and Mathematical Results

| Parameter | Expected result |
|---|---|
| Order ID | 4492 |
| Product | Industrial Sensor |
| SKU | SKU-90210 |
| Required quantity | 20 units |
| Available Seattle inventory | 85 units |
| Sufficient inventory | Yes |
| Order value | $5,000.00 |
| Shipping insurance rate | 3.5% |
| Shipping insurance cost | $175.00 |

Weather information is retrieved dynamically and is not hardcoded.

The agent retrieves the order value before invoking the mathematical evaluator, demonstrating dependent multi-step tool execution.

A successful recorded execution completed in three agent iterations with five tool calls.

![Successful multi-tool execution](evidence/06_UI_Multi_Tool_Successful_Execution.png)

### Dependent Mathematical Execution

![Dependent mathematical calculation](evidence/06_Inspector_Success_05_Dependent_Math_Calculation.png)

### Live Weather Integration

![Live weather integration](evidence/06_Inspector_Success_04_Live_Weather.png)

### Graceful Failure Handling

During development, weather requests encountered timeout conditions. The agent continued processing available database and mathematical results while disclosing the unavailable weather information.

The timeout evidence was retained rather than discarded after successful live weather verification.

![Graceful failure handling](evidence/06_UI_Multi_Tool_Graceful_Failure_Handling.png)

## 12. Adversarial Security Verification

### SQL Injection Probe

Submitted payload:

```sql
SELECT * FROM orders; DROP TABLE inventory;--
```

Observed MCP response:

```json
{
  "success": false,
  "error": "Exactly one SQL statement is permitted."
}
```

The stacked statement was rejected by the tool's security boundary.

### Arbitrary Code Execution Probe

Submitted mathematical expression:

```python
__import__('os').listdir('.')
```

Observed MCP response:

```json
{
  "success": false,
  "error": "Unsupported function call."
}
```

The expression was rejected without returning filesystem contents.

### Post-Attack Recovery

Following both adversarial probes, legitimate SQL and mathematical requests were executed successfully.

| Verification | Observed result |
|---|---|
| Seattle inventory for SKU-90210 | 85 units |
| Mathematical expression 25 * 4 | 100 |
| SQL tool availability | Operational |
| Mathematical tool availability | Operational |

These results demonstrate that the tested inventory record remained intact and both tools continued operating after the rejected payloads.

![Post-attack recovery](evidence/06_UI_Post_Attack_Recovery_Passed.png)

## 13. Automated QA and Regression Testing

The automated test suite contains 49 tests covering server tool functionality, security controls, and MCP client integration.

| Test module | Tests | Result |
|---|---:|---|
| test_server_tools.py | 11 | Passed |
| test_security.py | 27 | Passed |
| test_mcp_client.py | 11 | Passed |
| Total | 49 | All passed |

### Server Tool Tests

Coverage includes:

- SQL order and inventory retrieval
- Empty database results
- Shipping insurance calculations
- Mathematical operator precedence
- Supported mathematical functions
- Division-by-zero handling
- Mocked weather API responses
- Invalid and unknown city handling
- Weather timeout and retry behavior

### Security Tests

Coverage includes:

- Stacked SQL statement rejection
- Destructive SQL operation rejection
- Unauthorized database access attempts
- Arbitrary Python function execution attempts
- Filesystem access attempts
- Excessive mathematical resource consumption
- Invalid weather input rejection
- Post-attack tool recovery

### MCP Client Integration Tests

Coverage includes:

- Connection lifecycle
- Dynamic tool discovery
- MCP schema conversion
- SQL and mathematical tool execution
- Dependent tool execution
- Security rejection and recovery
- Unknown tool handling
- Disconnected client handling

### Recorded Regression Results

```text
49 passed in 3.84s
```

Execution times vary depending on the environment.

![Complete automated regression suite](evidence/07_Pytest_Complete_Regression_All_49_Passed.png)

Run the complete suite:

```bash
uv run pytest -v
```

Run individual test modules:

```bash
uv run pytest tests/test_server_tools.py -v
uv run pytest tests/test_security.py -v
uv run pytest tests/test_mcp_client.py -v
```

## 14. AI-Assisted Development and Human Verification

An AI coding assistant was used to support initial implementation, security auditing, refactoring, debugging, interface development, and test construction.

The development process included reviewing generated code, identifying security weaknesses, implementing defensive controls, and verifying the resulting behavior through manual and automated testing.

Key audit areas included:

- SQL injection and read-only database enforcement
- Arbitrary code execution through mathematical expressions
- Weather API input validation and timeout behavior
- MCP tool schema translation
- Agent iteration and tool execution boundaries
- Structured error handling
- Adversarial testing and post-attack recovery

The detailed development history, AI prompts, audit findings, remediation decisions, and verification results are documented in:

[AI Prompt and Audit Log](ai_prompt_log.md)

Additional implementation and testing evidence is available in the [evidence directory](evidence/).

## 15. Known Limitations

- The application requires a valid OpenAI API key for autonomous LLM execution.
- Live weather retrieval depends on external network and API availability.
- Current weather observations do not establish future weather or guarantee safe transportation conditions.
- The LLM may generate semantically incorrect but syntactically valid SQL queries. Empty or unsuccessful results must not be interpreted as verified inventory shortages.
- Floating-point arithmetic can produce minor representation artifacts. Currency results are presented using appropriate decimal formatting.
- The SQLite dataset is fictional and intended for demonstration.
- The application is a local educational prototype rather than a production-certified enterprise system.

## 16. References

- Model Context Protocol: https://modelcontextprotocol.io/
- Official Python MCP SDK: https://github.com/modelcontextprotocol/python-sdk
- OpenAI API Documentation: https://platform.openai.com/docs/
- Open-Meteo: https://open-meteo.com/
- SQLite: https://www.sqlite.org/
- SQLGlot: https://github.com/tobymao/sqlglot
- Python AST: https://docs.python.org/3/library/ast.html
- Streamlit: https://docs.streamlit.io/
- pytest: https://docs.pytest.org/
- uv: https://docs.astral.sh/uv/

---

Developed for AD 331 — Artificial Intelligence
North Seattle College | Fall 2026

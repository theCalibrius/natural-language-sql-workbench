# Natural Language SQL Workbench

Two interfaces explore the same sales questions with different output contracts. An orders agent carries query results into conversational follow-ups. A Streamlit dashboard turns a question into inspectable SQL, a result table and a chart. The two applications retain their separate 2025 schemas.

| Interface | Database | Historical schema |
|---|---|---|
| Conversational agent | `sales_demo.db` | `orders(id, item, qty, price, order_date)` |
| Sales dashboard | `recent_sales.db` | `sales(id, item, qty, price, sale_date)` |

## Run the offline example

Use Python 3.11 or later with the standard `sqlite3` module. The core, fixture builder and command-line demo have no third-party dependencies. Run from the repository root.

```sh
python3 projects/database.py
python3 projects/txt_to_sql_agent.py
python3 -m unittest discover -s tests -v
```

The agent queries the May 1 orders and returns a row containing **68.92**. Its second turn explains the amount using the preceding result. Offline mode uses two fixed demonstration turns. The dashboard's fixed example groups May 2024 sales by item; the first row is **Bible, 12 units**.

The builder maps the eight recovered example transactions into the two schemas. It publishes complete databases under the ignored `data/` directory, leaves existing files intact and resolves paths relative to the module. Each interface can initialize its own fixture on first use.

## Architecture

```mermaid
flowchart TD
    A[Orders question and last four turns] --> M[Plan a query or a follow-up answer]
    M -->|SQL| O[Authorized orders query]
    O --> H[Return rows and retain conversation evidence]
    M -->|Follow-up text| H
    B[Dashboard form] --> P[Generate SQL and chart fields]
    P --> V[Validate chart specification]
    V --> S[Authorized sales query]
    S --> R[Validate returned axes and values]
    R --> U[Show SQL, table and chart in Streamlit]
    O -. SQLite policy .-> G[Read-only URI, authorizer and execution limits]
    S -. SQLite policy .-> G
```

The agent accepts a single SQL tool request or a follow-up answer based on prior turns. It displays query results directly. Failed turns do not enter history. The dashboard requests five JSON fields: SQL, two axes, chart title and chart type. It checks schema and types, allows bar and line charts, and validates axes against the actual result columns. Empty results have their own UI state.

### Query execution boundary

Both interfaces use a fresh read-only SQLite connection to their own generated fixture. The executor checks the expected schema, enables query-only mode and installs a default-deny SQLite authorizer. It permits selections, approved column reads on the configured table, and a small aggregate/date function list. SQLite prepares one statement. Writes, schema changes, attachment, metadata queries and unapproved functions are rejected.

Each query returns up to 50 rows with an explicit truncation flag. Connection limits bound expression depth, compiled operations, individual values and column counts. A progress callback enforces an instruction budget and checks a half-second deadline; lock waits have a separate timeout. Returned text is capped and binary/nonfinite values are rejected. This boundary is designed for the included local fixture. It does not sandbox arbitrary uploaded databases or guarantee that a permitted query answers the intended question.

## Streamlit and hosted configuration

Install optional components in a virtual environment when needed.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-dashboard.txt
streamlit run projects/sql_agent_dashboard_generator.py
```

Submit the prefilled question for a credential-free chart. The form shows generated SQL alongside its tabular and visual results. Rendering uses Streamlit's native chart functions, with no temporary PNGs. The core chart-planning path has offline tests. The Streamlit application test runs when that package is installed.

For model-generated questions in either interface, install the optional SDK and export `OPENAI_API_KEY` in the invoking shell. `CHAT_MODEL` defaults to `gpt-4o-mini`. `.env.example` lists the environment variable names. The applications do not load dotenv files.

```sh
python -m pip install -r requirements-hosted.txt
python projects/txt_to_sql_agent.py --hosted "What was the total revenue on 2024-05-01?" "Explain the previous answer."
```

For the dashboard, install both optional manifests and enable **Use hosted model**. Hosted requests contain the schema and question. Agent follow-ups also send recent questions and results. Credentials should remain in the environment. The optional dependency ranges and live provider behavior were not verified during modernization.

## Files and test coverage

| Path | Responsibility |
|---|---|
| `projects/txt_to_sql_agent.py` | Orders tool selection, conversation evidence and CLI |
| `projects/sql_agent_dashboard_generator.py` | Chart contract, result validation and Streamlit form |
| `projects/database.py` | Fixture creation, table-specific authorization and bounded execution |
| `projects/model_io.py` | Hosted request, question checks and JSON parsing |
| `fixtures/transactions.csv` | Distributable sample transactions |
| `tests/test_workbench.py` | Fresh fixture, query-policy, agent, chart and optional Streamlit application tests |

Tests cover known quantities and revenue, repeat initialization, wrong schemas, denied operations, bounded work, truncation, empty charts, malformed plans and conversational follow-ups. Offline tests inject model replies. A model can still generate plausible but semantically incorrect SQL or an inaccurate follow-up. Data volumes, currencies and reporting periods are deliberately limited. No live-model accuracy or latency benchmark is available.

## Historical provenance

The `historical-2025` tag points to `102e7832413e`. The 12 historical commits reconstruct selected June–July 2025 VS Code saves. Author dates reflect those saves. Committer dates record the November 2026 import. Commit subjects and boundaries were selected during reconstruction. Use `git diff historical-2025..main -- projects` to inspect the evolution.

The original agent experimented with LangChain tool descriptions and memory; the dashboard separately generated SQL and plotting parameters for Streamlit. The November 2026 AI-assisted modernization keeps those applications and their seed data, replaces legacy agent/chain calls with explicit JSON contracts, moves authorization into SQLite, and adds the reproducible fixtures, tests and documentation.

# Natural Language SQL Workbench

Ask a sales question, inspect the SQL and see which rows support the answer. The orders agent carries results into a follow-up. A separate Streamlit application requests SQL and a chart specification, checks the returned columns, then renders the table and chart. In both paths, SQLite enforces which data a generated statement can read.

[Follow two questions through the offline workbench](examples/workbench.md). The capture includes the May 1 revenue calculation, chart axes and data, and a rejected write. The plans are fixed and the database results are computed. Streamlit rendering and live model planning remain unverified.

| Interface | Database | Historical schema |
|---|---|---|
| Conversational agent | `sales_demo.db` | `orders(id, item, qty, price, order_date)` |
| Sales dashboard | `recent_sales.db` | `sales(id, item, qty, price, sale_date)` |

## Run the offline example

Use Python 3.11 or later with the standard `sqlite3` module. The core, fixture builder and command-line demo have no third-party dependencies. Run from the repository root.

```sh
python3 examples/workbench.py
python3 projects/txt_to_sql_agent.py
python3 -m unittest discover -s tests -v
```

The first command exercises both schemas in temporary databases. The second runs two conversational turns and returns **$68.92** for May 1. For persistent fixtures, `python3 projects/database.py` builds both under the ignored `data/` directory using the eight [seed transactions](fixtures/transactions.csv).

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

## Inspect the implementation

Start with the [SQLite authorizer and progress handler](projects/database.py), then follow the [orders agent](projects/txt_to_sql_agent.py) or [chart validation and rendering](projects/sql_agent_dashboard_generator.py). The [provider adapter](projects/model_io.py) parses model responses; each application validates its own output contract.

The [offline tests](tests/test_workbench.py) cover known aggregates, rejected statements, truncation, work limits, missing databases, malformed plans, empty charts and follow-ups. A permitted statement can still answer the wrong question. The agent retains four turns and does not independently fact-check generated explanations.

## Historical provenance

The `historical-2025` tag points to `102e7832413e`. The 12 historical commits reconstruct selected June–July 2025 VS Code saves. Author dates reflect those saves. Committer dates record the November 2026 import. Commit subjects and boundaries were selected during reconstruction. Use `git diff historical-2025..main -- projects` to inspect the evolution.

The original agent experimented with LangChain tool descriptions and memory; the dashboard separately generated SQL and plotting parameters for Streamlit. The November 2026 AI-assisted modernization keeps those applications and their seed data, replaces legacy agent/chain calls with explicit JSON contracts, moves authorization into SQLite, and adds the reproducible fixtures, tests and documentation.

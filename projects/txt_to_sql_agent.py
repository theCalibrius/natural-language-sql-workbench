import sqlite3, time, json, os, re, pandas as pd
from pydantic import BaseModel, Field, PositiveInt
from langchain.memory import ConversationBufferMemory
from langchain.tools import tool
from langchain.agents import initialize_agent, AgentType
from langchain_openai import ChatOpenAI

# print("cwd:", os.getcwd())  # see what working directory we are in

# import datetime as dt

# # create SQLITE sample DB:
# conn = sqlite3.connect("sales_demo.db")
# cur = conn.cursor()
# cur.execute("""
# CREATE TABLE IF NOT EXISTS orders(
# id INTEGER PRIMARY KEY,
# item TEXT,
# qty INTEGER,
# price REAL,
# order_date TEXT
# )
# """)
# cur.executemany(
#     "INSERT INTO orders VALUES(?,?,?,?,?)",
#     [
#         (1, "Bible", 3, 12.99, "2024-05-01"),
#         (2, "Rosary", 5, 5.99, "2024-05-01"),
#         (3, "Bible", 2, 12.99, "2024-05-03"),
#         (4, "Prayer Card", 4, 1.50, "2024-05-03"),
#         (5, "Crucifix", 1, 24.99, "2024-05-04"),
#         (6, "Bible", 6, 12.99, "2024-05-04"),
#         (7, "Hymnal", 2, 18.00, "2024-05-04"),
#         (8, "Bible", 1, 12.99, "2024-05-05"),
#     ],
# )
# conn.commit()
# conn.close()
# print("sales_demo.db ready")


# conn = sqlite3.connect("sales_demo.db")
# count = conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
# print("rows:", count)


# class RunQueryArgs(BaseModel):
#     sql_query: str = Field(..., description="SQL SELECT statement to execute")
#     top_k: PositiveInt | None = Field(
#         None, description="Return at most this many rows (defaults to all)"
#     )


# old deprecated attempt:
# def run_query(sql_query: str, top_k: int = 50) -> str:
#     start = time.time()

#     # guard: only SELECT
#     if not re.match(r"^\s*SELECT", sql_query, re.I):
#         raise ValueError("Only SELECT queries are permitted.")
#     if "update" in sql_query.lower() or "insert" in sql_query.lower:
#         raise ValueError("Mutation keywords are forbidden.")

#     # Row cap
#     if "limit" not in sql_query.lower():
#         sql_query = f"{sql_query.rstrip(';')} LIMIT ?"

#     db_path = os.getenv("TEST_DB_PATH", "sales_demo.db")
#     with sqlite3.connect(db_path, uri=True, check_same_thread=False) as conn:
#         cur = conn.execute(sql_query, (top_k))
#         rows = cur.fetchall()
#         cols = [d[0] for d in cur.description]
#         df = pd.DataFrame(rows, columns=cols)

#     # Serialize
#     result = df.to_dict(orient="records")

#     # Log
#     elapsed = round(time.time() - start, 3)
#     with open("tool.log", "a") as f:
#         f.write(f"{time.time()}\t{sql_query}\t{len(df)}\t{elapsed}\n")

#     # ...perform query, apply top_k
#     return json.dumps(result, ensure_ascii=False)


# run_query = Tool(
#     name="run_query",
#     description="Execute a read-only SQL query on the sales_demo orders DB",
#     func=run_query,
#     args_schema=RunQueryArgs,
# )


@tool
def run_query(input: str) -> str:
    """Query the SINGLE 'orders' table in sales_demo.db. NEVER use other tables.

    Schema STRICTLY ENFORCED:
    - Table name: orders (NOT sales, transactions, etc.)
    - Columns: id, item, qty, price, order_date

    Rules:
    1. Only SELECT queries allowed
    2. Table MUST be 'orders'
    3. Invalid columns will fail
    4. LIMIT 50 auto-added if missing

    Examples (CORRECT):
    - SELECT SUM(qty*price) FROM orders WHERE order_date = '2024-05-01'
    - SELECT item, price FROM orders LIMIT 5

    Examples (WRONG):
    - SELECT * FROM sales  # Invalid table
    - SELECT customer FROM orders  # Invalid column
    """

    sql_query = input.strip()
    # hard-cap if no LIMIT
    if "limit" not in sql_query.lower():
        sql_query += " LIMIT 50"

    # guard: SELECT only
    if not sql_query.lower().lstrip().startswith("select"):
        raise ValueError("Only SELECT queries are permitted.")

    # Enforce table name
    if "from orders" not in sql_query:  # Enforce table name
        raise ValueError("Only queries against 'orders' table are permitted")

    db_path = os.getenv("TEST_DB_PATH", "sales_demo.db")
    with sqlite3.connect(db_path, uri=True, check_same_thread=False) as conn:
        cur = conn.execute(sql_query)
        rows = cur.fetchall()
        cols = [d[0] for d in cur.description]
        df = pd.DataFrame(rows, columns=cols)

    return df.to_json(orient="records", ensure_ascii=False)


llm = ChatOpenAI(model="gpt-4.1", temperature=0)
memory = ConversationBufferMemory(
    input_key="input", memory_key="chat_history", return_messages=True
)

agent = initialize_agent(
    tools=[run_query],
    llm=llm,
    agent="chat-conversational-react-description",
    memory=memory,
    verbose=True,
)


agent.invoke({"input": "What was the total revenue (qty × price) for 2024-05-01?"})
agent.invoke(
    {"input": "Explain the previous answer in one sentence a child could understand."}
)
agent.invoke({"input": "How many orders containts the item 'Bible'?"})

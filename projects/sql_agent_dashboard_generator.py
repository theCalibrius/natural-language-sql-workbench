import sqlite3, time, json, os, re, pandas as pd
from langchain_openai import ChatOpenAI
from langchain.chains import LLMChain
from langchain.prompts import PromptTemplate
import matplotlib as plt


# Generate SQLite DB with small test dataset
conn = sqlite3.connect("recent_sales.db")
cur = conn.cursor()

# # Create sample table
# cur.execute("""
# CREATE TABLE IF NOT EXISTS sales (
#     id INTEGER PRIMARY KEY,
#     item TEXT,
#     qty INTEGER,
#     price REAL,
#     sale_date TEXT
# )
# """)

# # Insert test data
# cur.executemany(
#     """
# INSERT INTO sales (item, qty, price, sale_date)
# VALUES (?,?,?,?)
# """,
#     [
#         ("Bible", 3, 12.99, "2024-05-01"),
#         ("Rosary", 5, 5.99, "2024-05-01"),
#         ("Bible", 2, 12.99, "2024-05-03"),
#         ("Prayer Card", 4, 1.50, "2024-05-03"),
#         ("Crucifix", 1, 24.99, "2024-05-04"),
#         ("Bible", 6, 12.99, "2024-05-04"),
#         ("Hymnal", 2, 18.00, "2024-05-04"),
#         ("Bible", 1, 12.99, "2024-05-05"),
#     ],
# )
# conn.commit()
# conn.close()
# print("recent_sales.db ready")

conn = sqlite3.connect("recent_sales.db")
count = conn.execute("SELECT COUNT(*) FROM sales").fetchone()[0]
print("rows:", count)

# Create chain
llm = ChatOpenAI(model="gpt-3.5-turbo", temperature=0)
prompt = PromptTemplate.from_template("""
Generate **read-only SELECTs** compatible with SQLite for the sales table (columns:  id, item, qty, price, sale_date) as well as a chart config (x_axis, y_axis, title, chart_type) based on the user question below. 
Return output as JSON object with keys:
- sql_query
- x_axis
- y_axis
- title
- chart_type
                                      
User Question: ```{question}```

""")

sql_chain = LLMChain(llm=llm, prompt=prompt)


def execute_query(sql_query):
    db_path = os.getenv("TEST_DB_PATH", "recent_sales.db")
    with sqlite3.connect(db_path, uri=True, check_same_thread=False) as conn:
        cur = conn.execute(sql_query)
        rows = cur.fetchall()
        cols = [d[0] for d in cur.description]
        df = pd.DataFrame(rows, columns=cols)
    return df


response = sql_chain.invoke({"question": "Quantities per item sold in May"})
print("response:", response)


def generate_chart(dataFrame, x_axis_label, y_axis_label, chart_title, chart_type):
    dataFrame.plot(x=x_axis_label, y=y_axis_label, kind=chart_type, title=chart_title)
    plt.plot()


parsed = json.loads(response["text"])
print("parsed:", parsed)
print("sql_query:", parsed["sql_query"])
data = execute_query(parsed["sql_query"])
print("data:", data)

generate_chart(
    data, parsed["x_axis"], parsed["y_axis"], parsed["title"], parsed["chart_type"]
)

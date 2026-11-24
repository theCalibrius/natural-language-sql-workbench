"""Run both offline plans against temporary synthetic databases and print Markdown."""
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "projects"))
from database import QueryError, initialize, run_query
from sql_agent_dashboard_generator import QUESTION, offline_reply, prepare_chart
from txt_to_sql_agent import FOLLOW_UP, REVENUE, OrdersAgent, demo_reply


def main():
    print("# Sales questions, from plan to result\n")
    print("The offline planners return fixed specifications. Both SQL statements below execute "
          "against fresh eight-row SQLite fixtures. The chart section records the data passed to the UI.\n")
    with tempfile.TemporaryDirectory() as folder:
        directory = Path(folder)
        for table in ("orders", "sales"):
            initialize(table, directory)
        agent = OrdersAgent(demo_reply, directory)
        first = agent.ask(REVENUE)
        print(f"## Orders conversation\n\n**{REVENUE}**\n\n```sql\n{first['sql']}\n```\n")
        print(f"| {first['columns'][0]} |\n|---:|\n| {first['rows'][0][0]} |\n")
        print(f"**{FOLLOW_UP}** {agent.ask(FOLLOW_UP)}\n")
        chart, result = prepare_chart(QUESTION, offline_reply, directory)
        print(f"## Sales dashboard\n\n**{QUESTION}**\n\n```sql\n{chart.sql_query}\n```\n")
        print(f"Chart: **{chart.title}** · {chart.chart_type} · x = `{chart.x_axis}` · y = `{chart.y_axis}`\n")
        print(f"| {result.columns[0]} | {result.columns[1]} |\n|---|---:|")
        for item, units in result.rows:
            print(f"| {item} | {units} |")
        print("\n## Database authorization\n")
        statement = "DELETE FROM orders"
        try:
            run_query(statement, "orders", directory)
        except QueryError as exc:
            print(f"`{statement}` → `{exc}`")
        else:
            raise RuntimeError("The fixture accepted a write.")
        count = run_query("SELECT count(*) FROM orders", "orders", directory)
        print(f"\nRows remaining: {count.rows[0][0]}.\n\nReproduce with `python3 examples/workbench.py`.")


if __name__ == "__main__":
    main()

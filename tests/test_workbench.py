import importlib.util
import json
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
from contextlib import closing

PROJECTS = Path(__file__).resolve().parents[1] / "projects"
sys.path.insert(0, str(PROJECTS))
from database import QueryError, initialize, run_query
from sql_agent_dashboard_generator import Chart, EXAMPLE, QUESTION, offline_reply, prepare_chart
from txt_to_sql_agent import FOLLOW_UP, OrdersAgent, REVENUE, demo_reply


class WorkbenchTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name)
        for table in ("orders", "sales"):
            initialize(table, self.directory)

    def query(self, sql):
        return run_query(sql, "orders", self.directory)

    def test_fixtures_and_aggregation(self):
        initialize("orders", self.directory)
        self.assertEqual(self.query("SELECT count(*) FROM orders").rows, [(8,)])
        self.assertEqual(self.query("SELECT sum(qty) FROM orders WHERE item='Bible'").rows, [(12,)])
        self.assertEqual(self.query("SELECT item FROM orders WHERE qty=0").rows, [])

    def test_query_denials(self):
        before = initialize("orders", self.directory).read_bytes()
        for sql in ["DELETE FROM orders", "UPDATE orders SET qty=0", "CREATE TABLE extra(id)",
                    "ATTACH DATABASE ':memory:' AS extra", "PRAGMA user_version", "BEGIN",
                    "SELECT name FROM sqlite_schema", "SELECT * FROM sales",
                    "SELECT sale_date FROM orders", "SELECT id FROM orders; SELECT 1",
                    "SELECT randomblob(8)", "EXPLAIN DELETE FROM orders"]:
            with self.subTest(sql=sql), self.assertRaises(QueryError):
                self.query(sql)
        self.assertEqual(initialize("orders", self.directory).read_bytes(), before)

    def test_missing_database(self):
        with self.assertRaises(QueryError):
            run_query("SELECT * FROM orders", "orders", self.directory / "absent")
        self.assertFalse((self.directory / "absent").exists())

    def test_fixture_schema_and_result_types(self):
        with self.assertRaisesRegex(QueryError, "JSON-compatible"):
            self.query("SELECT CAST(item AS BLOB) FROM orders")
        with closing(sqlite3.connect(initialize("orders", self.directory))) as conn:
            conn.execute("ALTER TABLE orders RENAME COLUMN order_date TO sale_date")
        with self.assertRaisesRegex(QueryError, "expected orders schema"):
            self.query("SELECT count(*) FROM orders")

    def test_row_and_work_budgets(self):
        result = self.query("SELECT a.id FROM orders a CROSS JOIN orders b ORDER BY a.id")
        self.assertEqual(len(result.rows), 50)
        self.assertTrue(result.truncated)
        tables = ", ".join(f"orders AS t{i}" for i in range(8))
        with self.assertRaisesRegex(QueryError, "interrupted"):
            self.query("SELECT count(*) FROM " + tables)

    def test_conversation(self):
        agent = OrdersAgent(demo_reply, self.directory)
        self.assertEqual(agent.ask(REVENUE)["rows"], [(68.92,)])
        self.assertIn("68.92", agent.ask(FOLLOW_UP))
        self.assertEqual(len(agent.history), 2)

    def test_invalid_agent_output(self):
        for raw in ["plain text", "[]", '{"sql_query": 1}', '{"answer": "unsupported"}',
                    '{"sql_query": "select * from sales"}']:
            agent = OrdersAgent(lambda *_: raw, self.directory)
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                agent.ask(REVENUE)
            self.assertFalse(agent.history)

    def test_chart_example_and_empty(self):
        spec, result = prepare_chart(QUESTION, offline_reply, self.directory)
        self.assertEqual(result.rows[0], ("Bible", 12))
        self.assertEqual(spec.y_axis, "units")
        empty = {**EXAMPLE, "sql_query": "SELECT item, qty AS units FROM sales WHERE qty < 0"}
        _, result = prepare_chart(QUESTION, lambda *_: json.dumps(empty), self.directory)
        self.assertFalse(result.rows)

    def test_invalid_charts(self):
        for update in [{"chart_type": "pie"}, {"x_axis": "missing"}, {"y_axis": "item"},
                       {"sql_query": "SELECT item, item AS units FROM sales"},
                       {"sql_query": "SELECT order_date FROM sales"}, {"title": []}]:
            with self.subTest(update=update), self.assertRaises(ValueError):
                prepare_chart(QUESTION, lambda *_: json.dumps({**EXAMPLE, **update}), self.directory)
        for raw in ["{}", "no JSON here"]:
            with self.assertRaises(ValueError):
                Chart.parse(raw)

    @unittest.skipUnless(importlib.util.find_spec("streamlit"), "Streamlit optional dependency unavailable")
    def test_streamlit_form(self):
        from streamlit.testing.v1 import AppTest
        app = AppTest.from_file(str(PROJECTS / "sql_agent_dashboard_generator.py")).run()
        app.button[0].click().run()
        self.assertFalse(app.exception)
        self.assertFalse(app.error)
        self.assertEqual(len(app.dataframe), 1)
        self.assertIn("SUM(qty)", app.code[0].value)


if __name__ == "__main__":
    unittest.main()

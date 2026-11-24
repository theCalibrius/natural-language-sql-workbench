"""Streamlit question-to-chart application for the historical sales schema."""
from dataclasses import dataclass
import json
import math

from database import DATA, initialize, run_query
from model_io import hosted_reply, object_from, validate_question

PROMPT = """Given sales(id,item,qty,price,sale_date), generate a single read-only SQLite query
and chart specification as JSON with keys sql_query, x_axis, y_axis, title, chart_type.
Use distinct result column names, a numeric y_axis and a bar or line chart."""
QUESTION = "Which items sold the most units in May 2024?"
EXAMPLE = {"sql_query": "SELECT item, SUM(qty) AS units FROM sales WHERE sale_date >= '2024-05-01' "
                        "AND sale_date < '2024-06-01' GROUP BY item ORDER BY units DESC, item",
           "x_axis": "item", "y_axis": "units", "title": "Units sold in May 2024", "chart_type": "bar"}


@dataclass(frozen=True)
class Chart:
    sql_query: str
    x_axis: str
    y_axis: str
    title: str
    chart_type: str

    @classmethod
    def parse(cls, raw):
        fields = object_from(raw)
        if fields.keys() != cls.__annotations__.keys() or not all(isinstance(v, str) and v.strip() for v in fields.values()):
            raise ValueError("Expected five nonempty chart specification fields.")
        chart = cls(**fields)
        if chart.chart_type not in ("bar", "line") or chart.x_axis == chart.y_axis or len(chart.title) > 160:
            raise ValueError("Invalid chart type, axes or title.")
        return chart


def offline_reply(instructions, payload):
    if payload["question"] != QUESTION:
        raise ValueError("Select hosted mode to ask a different question.")
    return json.dumps(EXAMPLE)


def prepare_chart(question, reply, directory=DATA):
    validate_question(question)
    chart = Chart.parse(reply(PROMPT, {"question": question}))
    result = run_query(chart.sql_query, "sales", directory)
    if chart.x_axis not in result.columns or chart.y_axis not in result.columns:
        raise ValueError("Chart axes must name columns returned by SQL.")
    x, y = result.columns.index(chart.x_axis), result.columns.index(chart.y_axis)
    for row in result.rows:
        if row[x] is None or not isinstance(row[y], (int, float)) or not math.isfinite(row[y]):
            raise ValueError("Chart rows need a category and finite numeric values.")
    return chart, result


def main():
    import streamlit as st

    st.title("Sales query workbench")
    hosted = st.toggle("Use hosted model", value=False)
    with st.form("query_form"):
        question = st.text_input("Sales question", value=QUESTION, disabled=not hosted)
        submitted = st.form_submit_button("Run query")
    if submitted:
        try:
            initialize("sales")
            chart, result = prepare_chart(question, hosted_reply if hosted else offline_reply)
            st.code(chart.sql_query, language="sql")
            if not result.rows:
                st.info("The query matched no rows.")
                return
            if result.truncated:
                st.caption(f"Showing the first {len(result.rows)} rows.")
            records = [dict(zip(result.columns, row)) for row in result.rows]
            st.dataframe(records)
            st.text(chart.title)
            plot = st.bar_chart if chart.chart_type == "bar" else st.line_chart
            plot(records, x=chart.x_axis, y=chart.y_axis)
        except (OSError, ValueError) as exc:
            st.error(str(exc))


if __name__ == "__main__":
    main()

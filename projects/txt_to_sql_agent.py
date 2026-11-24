"""A conversational SQL tool for the original orders database."""
import argparse
import json

from database import DATA, initialize, run_query
from model_io import hosted_reply, object_from, validate_question

INSTRUCTIONS = """Use orders(id,item,qty,price,order_date). For new data questions return JSON
{"sql_query":"..."} with a single read-only SQLite query. Use distinct column aliases.
For a follow-up answerable from prior turns return {"answer":"..."} based only on that evidence."""
REVENUE = "What was the total revenue on 2024-05-01?"
FOLLOW_UP = "Explain the previous answer."
REVENUE_SQL = "SELECT ROUND(SUM(qty * price), 2) AS revenue FROM orders WHERE order_date = '2024-05-01'"


def demo_reply(instructions, payload):
    if payload["question"] == REVENUE:
        return json.dumps({"sql_query": REVENUE_SQL})
    if payload["question"] == FOLLOW_UP and payload["history"]:
        record = payload["history"][-1]["result"]
        if isinstance(record, dict) and record.get("columns") == ["revenue"] and record["rows"]:
            return json.dumps({"answer": f"Sales on May 1 totaled ${record['rows'][0][0]:.2f}."})
    raise ValueError("Offline mode supports the two documented demo turns.")


class OrdersAgent:
    def __init__(self, reply, directory=DATA):
        self.reply = reply
        self.directory = directory
        self.history = []

    def ask(self, question):
        validate_question(question)
        action = object_from(self.reply(INSTRUCTIONS, {"question": question, "history": self.history}))
        if action.keys() == {"sql_query"}:
            result = run_query(action["sql_query"], "orders", self.directory)
            output = {"sql": action["sql_query"], "columns": list(result.columns),
                      "rows": result.rows, "truncated": result.truncated}
        elif action.keys() == {"answer"} and self.history and isinstance(action["answer"], str) and action["answer"].strip():
            output = action["answer"]
        else:
            raise ValueError("Expected a SQL tool request or a follow-up answer.")
        self.history = (self.history + [{"question": question, "result": output}])[-4:]
        return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hosted", action="store_true")
    parser.add_argument("questions", nargs="*", help="Quoted questions, one argument per turn")
    args = parser.parse_args()
    if args.hosted and not args.questions:
        parser.error("Pass at least one question for hosted mode.")
    try:
        initialize("orders")
        agent = OrdersAgent(hosted_reply if args.hosted else demo_reply)
        for question in args.questions or [REVENUE, FOLLOW_UP]:
            print(question)
            print(json.dumps(agent.ask(question), ensure_ascii=False))
    except (ValueError, OSError) as exc:
        parser.exit(1, f"{exc}\n")


if __name__ == "__main__":
    main()

# Sales questions, from plan to result

The offline planners return fixed specifications. Both SQL statements below execute against fresh eight-row SQLite fixtures. The chart section records the data passed to the UI.

## Orders conversation

**What was the total revenue on 2024-05-01?**

```sql
SELECT ROUND(SUM(qty * price), 2) AS revenue FROM orders WHERE order_date = '2024-05-01'
```

| revenue |
|---:|
| 68.92 |

**Explain the previous answer.** Sales on May 1 totaled $68.92.

## Sales dashboard

**Which items sold the most units in May 2024?**

```sql
SELECT item, SUM(qty) AS units FROM sales WHERE sale_date >= '2024-05-01' AND sale_date < '2024-06-01' GROUP BY item ORDER BY units DESC, item
```

Chart: **Units sold in May 2024** · bar · x = `item` · y = `units`

| item | units |
|---|---:|
| Bible | 12 |
| Rosary | 5 |
| Prayer Card | 4 |
| Hymnal | 2 |
| Crucifix | 1 |

## Database authorization

`DELETE FROM orders` → `SQLite rejected the query or could not read the fixture: not authorized`

Rows remaining: 8.

Reproduce with `python3 examples/workbench.py`.

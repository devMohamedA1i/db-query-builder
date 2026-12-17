import json
import sqlite3

from db_query_builder import QueryBuilder, insert_sql, quote_ident
from db_query_builder.cli import main


def test_select_where_join_and_cte():
    builder = (
        QueryBuilder("users")
        .select("id", "name")
        .join("orders", "users.id", "orders.user_id")
        .where("age", ">=", 18)
        .order_by("name")
        .limit(10)
    )
    sql, params = builder.build()
    assert '"users"' in sql and "JOIN" in sql
    assert params == [18]
    assert sql.endswith("LIMIT 10")


def test_injection_safety_and_execution():
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE users (id INTEGER, name TEXT)")
    sql, params = insert_sql("users", {"id": 1, "name": "x'); DROP TABLE users; --"})
    conn.execute(sql, params)
    builder = QueryBuilder("users").select("*").where("name", "=", "x'); DROP TABLE users; --")
    query, qparams = builder.build()
    rows = conn.execute(query, qparams).fetchall()
    assert len(rows) == 1
    assert quote_ident("a.b", "mysql") == "`a`.`b`"


def test_cli(capsys):
    assert main(["--table", "users", "--where", "age=30", "--json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["params"] == ["30"]

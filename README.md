# db-query-builder

Parameterized SQL query builder with CTEs, joins, IN subqueries, and sqlite/postgres/mysql dialect adapters. Written in Python for storage engines, SQLite internals, and caching, it runs locally and its test suite is fully testable offline.

## Problem

String-formatted SQL invites injection. This builder validates identifiers, binds every value as a parameter, and renders dialect placeholders (`?`, `$1`, `%s`).

## Quickstart

1. Install:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
```

2. Build a query:

```bash
db-query-builder --table users --where age=30 --json
```

3. Execute safely in Python:

```bash
python3 -c "from db_query_builder import QueryBuilder; print(QueryBuilder('users').where('id','=',1).build())"
```

## Architecture

Identifiers are regex-validated then quoted per dialect; operators/directions whitelist-checked. WHERE builders append params in order so placeholders align; CTEs embed prebuilt subqueries.

## Usage

```python
from db_query_builder import QueryBuilder

builder = QueryBuilder("users").select("id").where("age", ">", 18)
sql, params = builder.build()
```

CLI flags: `--table`, `--column` (repeat), `--where col=value` (repeat), `--dialect`, `--limit`, and `--json`.

## License

Apache-2.0. See [LICENSE](LICENSE).

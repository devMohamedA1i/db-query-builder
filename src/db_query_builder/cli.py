"""CLI for db-query-builder."""

from __future__ import annotations

import argparse
import json

from . import __version__
from .core import QueryBuilder


def build_parser():
    p = argparse.ArgumentParser(prog="db-query-builder", description="Build parameterized SQL.")
    p.add_argument("--table", default="users")
    p.add_argument("--column", action="append", default=[])
    p.add_argument("--where", action="append", default=[], help="col=value")
    p.add_argument("--dialect", choices=["sqlite", "postgres", "mysql"], default="sqlite")
    p.add_argument("--limit", type=int, default=None)
    p.add_argument("--json", action="store_true")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    builder = QueryBuilder(args.table, dialect=args.dialect)
    if args.column:
        builder.select(*args.column)
    for item in args.where:
        col, _, val = item.partition("=")
        builder.where(col, "=", val)
    if args.limit is not None:
        builder.limit(args.limit)
    sql, params = builder.build()
    print(
        json.dumps({"sql": sql, "params": params}, indent=2) if args.json else f"{sql} :: {params}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

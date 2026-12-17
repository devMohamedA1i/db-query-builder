"""Parameterized SQL query builder with CTEs, joins, and dialect adapters."""

from __future__ import annotations

import re

_IDENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def quote_ident(name, dialect="sqlite"):
    parts = str(name).split(".")
    for part in parts:
        if not _IDENT.match(part) and part != "*":
            raise ValueError(f"invalid identifier: {part}")
    if dialect in {"postgres", "sqlite"}:
        return ".".join(f'"{p}"' for p in parts)
    if dialect == "mysql":
        return ".".join(f"`{p}`" for p in parts)
    raise ValueError(f"unknown dialect: {dialect}")


def placeholder(dialect="sqlite", index=0):
    if dialect == "postgres":
        return f"${index + 1}"
    if dialect == "mysql":
        return "%s"
    return "?"


class QueryBuilder:
    def __init__(self, table, dialect="sqlite"):
        self.table = quote_ident(table, dialect)
        self.dialect = dialect
        self._columns = []
        self._joins = []
        self._where = []
        self._params = []
        self._order = []
        self._limit = None
        self._offset = None
        self._ctes = []
        self._counter = 0

    def _param(self, value):
        idx = self._counter
        self._counter += 1
        self._params.append(value)
        return placeholder(self.dialect, idx)

    def select(self, *columns):
        self._columns = [quote_ident(c, self.dialect) if c != "*" else "*" for c in columns]
        return self

    def join(self, table, on_left, on_right, kind="INNER"):
        kind = kind.upper()
        if kind not in {"INNER", "LEFT", "RIGHT", "FULL", "CROSS"}:
            raise ValueError(f"invalid join kind: {kind}")
        self._joins.append(
            f"{kind} JOIN {quote_ident(table, self.dialect)} ON "
            f"{quote_ident(on_left, self.dialect)} = {quote_ident(on_right, self.dialect)}"
        )
        return self

    def where(self, column, op, value):
        if op.upper() == "IN":
            marks = ", ".join(self._param(v) for v in value)
            self._where.append(f"{quote_ident(column, self.dialect)} IN ({marks})")
        elif op.upper() == "IS NULL":
            self._where.append(f"{quote_ident(column, self.dialect)} IS NULL")
        elif op.upper() == "IS NOT NULL":
            self._where.append(f"{quote_ident(column, self.dialect)} IS NOT NULL")
        else:
            if op.upper() not in {"=", "!=", "<>", "<", "<=", ">", ">=", "LIKE"}:
                raise ValueError(f"invalid operator: {op}")
            self._where.append(
                f"{quote_ident(column, self.dialect)} {op.upper()} {self._param(value)}"
            )
        return self

    def where_in_subquery(self, column, subquery):
        self._where.append(f"{quote_ident(column, self.dialect)} IN ({subquery.sql()})")
        self._params.extend(subquery.params)
        return self

    def order_by(self, column, direction="ASC"):
        direction = direction.upper()
        if direction not in {"ASC", "DESC"}:
            raise ValueError(f"invalid direction: {direction}")
        self._order.append(f"{quote_ident(column, self.dialect)} {direction}")
        return self

    def limit(self, n):
        self._limit = int(n)
        return self

    def offset(self, n):
        self._offset = int(n)
        return self

    def with_cte(self, name, subquery):
        if not _IDENT.match(str(name)):
            raise ValueError(f"invalid cte name: {name}")
        self._ctes.append((str(name), subquery))
        return self

    @property
    def params(self):
        return self._params

    def sql(self):
        self._counter = 0
        # NOTE: params were appended during where() calls with positional
        # placeholders; postgres numbering follows insertion order.
        prefix = ""
        if self._ctes:
            ctes = ", ".join(
                f"{quote_ident(n, self.dialect)} AS ({q.sql()})" for n, q in self._ctes
            )
            prefix = f"WITH {ctes} "
        cols = ", ".join(self._columns) if self._columns else "*"
        sql = f"{prefix}SELECT {cols} FROM {self.table}"
        if self._joins:
            sql += " " + " ".join(self._joins)
        if self._where:
            sql += " WHERE " + " AND ".join(self._where)
        if self._order:
            sql += " ORDER BY " + ", ".join(self._order)
        if self._limit is not None:
            sql += f" LIMIT {self._limit}"
        if self._offset is not None:
            sql += f" OFFSET {self._offset}"
        return sql

    def build(self):
        return self.sql(), list(self._params)


def insert_sql(table, row, dialect="sqlite"):
    cols = list(row.keys())
    marks = ", ".join("?" if dialect != "postgres" else f"${i + 1}" for i in range(len(cols)))
    if dialect == "mysql":
        marks = ", ".join("%s" for _ in cols)
    col_sql = ", ".join(quote_ident(c, dialect) for c in cols)
    sql = f"INSERT INTO {quote_ident(table, dialect)} ({col_sql}) VALUES ({marks})"
    return sql, [row[c] for c in cols]

"""Thin database layer that works with both SQLite and MySQL.

All SQL in the project is written with ``?`` placeholders. When the
application runs on MySQL (PyMySQL driver) they are converted to ``%s``.
Rows are always returned as plain ``dict`` objects, and DATE / DATETIME /
DECIMAL values are normalised to ``str`` / ``float`` so the rest of the code
does not depend on the database engine.
"""
import datetime
import decimal
import os
import sqlite3
from urllib.parse import unquote, urlparse

import click
from flask import current_app, g

SCHEMA_DIR = os.path.join(os.path.dirname(__file__), "sql")


def _normalise(value):
    if isinstance(value, datetime.datetime):
        return value.strftime("%Y-%m-%d %H:%M:%S")
    if isinstance(value, datetime.date):
        return value.isoformat()
    if isinstance(value, decimal.Decimal):
        return float(value)
    return value


class Database:
    def __init__(self, url):
        self.url = url
        if url.startswith("sqlite:///"):
            self.kind = "sqlite"
            path = url[len("sqlite:///"):]
            if path != ":memory:":
                os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
            self.conn = sqlite3.connect(path)
            self.conn.row_factory = sqlite3.Row
            self.conn.execute("PRAGMA foreign_keys = ON")
        elif url.startswith(("mysql://", "mysql+pymysql://")):
            import pymysql  # imported lazily so SQLite users don't need it

            self.kind = "mysql"
            u = urlparse(url)
            self.conn = pymysql.connect(
                host=u.hostname or "127.0.0.1",
                port=u.port or 3306,
                user=unquote(u.username or "root"),
                password=unquote(u.password or ""),
                database=u.path.lstrip("/"),
                charset="utf8mb4",
                cursorclass=pymysql.cursors.DictCursor,
                autocommit=False,
            )
        else:
            raise ValueError("Unsupported DATABASE_URL: " + url)

    # -- helpers ---------------------------------------------------------
    def _sql(self, sql):
        return sql.replace("?", "%s") if self.kind == "mysql" else sql

    def query(self, sql, params=(), one=False):
        cur = self.conn.cursor()
        cur.execute(self._sql(sql), tuple(params))
        rows = [{k: _normalise(v) for k, v in dict(r).items()} for r in cur.fetchall()]
        cur.close()
        if one:
            return rows[0] if rows else None
        return rows

    def scalar(self, sql, params=()):
        row = self.query(sql, params, one=True)
        return list(row.values())[0] if row else None

    def execute(self, sql, params=()):
        cur = self.conn.cursor()
        cur.execute(self._sql(sql), tuple(params))
        last_id = cur.lastrowid
        cur.close()
        return last_id

    def commit(self):
        self.conn.commit()

    def rollback(self):
        self.conn.rollback()

    def close(self):
        self.conn.close()

    def run_script(self, script):
        if self.kind == "sqlite":
            self.conn.executescript(script)
        else:
            cur = self.conn.cursor()
            for statement in script.split(";"):
                if statement.strip():
                    cur.execute(statement)
            cur.close()
        self.commit()


def get_db():
    if "db" not in g:
        g.db = Database(current_app.config["DATABASE_URL"])
    return g.db


def close_db(_exc=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_schema(db):
    filename = "schema_mysql.sql" if db.kind == "mysql" else "schema_sqlite.sql"
    with open(os.path.join(SCHEMA_DIR, filename), encoding="utf-8") as f:
        db.run_script(f.read())


def init_app(app):
    app.teardown_appcontext(close_db)

    @app.cli.command("init-db")
    def init_db_command():
        """Drop and recreate all tables."""
        init_schema(get_db())
        click.echo("Database schema created.")

    @app.cli.command("seed")
    def seed_command():
        """Create the schema and load demo data."""
        from .seed import seed

        db = get_db()
        init_schema(db)
        seed(db)
        click.echo("Demo data loaded. Admin login: admin / Admin123")

"""Entry point.

    python run.py --setup-mysql   FIRST TIME: create the MySQL database + user (asks for the MySQL root password)
    python run.py                 start the website on http://127.0.0.1:5000
                                  (creates the tables and demo data automatically if the database is empty)
    python run.py --seed          reset the database to the demo data, then start
                                  (an existing database is upgraded automatically, data is kept)
    python run.py --debug         auto-reload while developing

The database connection is set in the file .env (DATABASE_URL).
"""
import getpass
import sys
import time
from urllib.parse import unquote, urlparse

from marhaba import create_app
from marhaba.db import Database, init_schema

app = create_app()
URL = app.config["DATABASE_URL"]


def explain_connection_error(exc):
    u = urlparse(URL)
    print("\n" + "=" * 70)
    print("Cannot connect to the database:", exc)
    print("=" * 70)
    if URL.startswith("mysql"):
        print(f"Database URL: mysql://{u.username}:****@{u.hostname}:{u.port or 3306}{u.path}")
        print("Check that:")
        print("  1. MySQL Server is running (Windows: Win+R -> services.msc -> MySQL80 -> Start)")
        print("  2. The database and user exist  ->  run:  python run.py --setup-mysql")
        print("  3. User / password / port in the file .env are correct")
        if "pymysql" in str(exc).lower() or isinstance(exc, ModuleNotFoundError):
            print("  4. The driver is installed  ->  pip install -r requirements.txt")
    print()
    sys.exit(1)


def connect(attempts=1):
    for i in range(attempts):
        try:
            return Database(URL)
        except Exception as exc:  # noqa: BLE001
            if i == attempts - 1:
                explain_connection_error(exc)
            print(f"Waiting for database ({i + 1}/{attempts})…")
            time.sleep(2)


def has_tables(db):
    try:
        db.query("SELECT id FROM users LIMIT 1")
        return True
    except Exception:  # noqa: BLE001
        db.rollback()
        return False


def load_demo_data(db):
    from marhaba.seed import seed

    init_schema(db)
    seed(db)
    print("Demo data loaded.  Admin: admin / Admin123   Tourist: tourist / Tourist123   Guide: lina / Guide123")


def setup_mysql():
    """Create the database and the application user with the MySQL root account."""
    import pymysql

    u = urlparse(URL)
    if not URL.startswith("mysql"):
        sys.exit("DATABASE_URL in .env is not a MySQL URL.")
    db_name, user, password = u.path.lstrip("/"), unquote(u.username), unquote(u.password or "")
    host, port = u.hostname or "127.0.0.1", u.port or 3306
    root_pw = getpass.getpass(f"MySQL root password for {host}:{port}: ")
    try:
        conn = pymysql.connect(host=host, port=port, user="root", password=root_pw, charset="utf8mb4")
    except Exception as exc:  # noqa: BLE001
        explain_connection_error(exc)
    with conn.cursor() as cur:
        cur.execute(f"CREATE DATABASE IF NOT EXISTS `{db_name}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
        for h in ("localhost", "127.0.0.1"):
            cur.execute("CREATE USER IF NOT EXISTS %s@%s IDENTIFIED BY %s", (user, h, password))
            cur.execute("ALTER USER %s@%s IDENTIFIED BY %s", (user, h, password))
            cur.execute(f"GRANT ALL PRIVILEGES ON `{db_name}`.* TO %s@%s", (user, h))
        cur.execute("FLUSH PRIVILEGES")
    conn.commit()
    conn.close()
    print(f"MySQL database '{db_name}' and user '{user}' are ready.")
    db = connect()
    load_demo_data(db)
    db.close()


if __name__ == "__main__":
    if "--setup-mysql" in sys.argv:
        setup_mysql()
        sys.exit(0)

    db = connect(attempts=15 if "--wait" in sys.argv else 1)
    if "--seed" in sys.argv or not has_tables(db):
        load_demo_data(db)
    else:
        from marhaba.upgrade import migrate

        changes = migrate(db)  # adds the v2 tables/columns to an existing database, keeps all data
        print("Database upgraded:", ", ".join(changes) if changes else "already up to date")
    db.close()
    print("Database:", "MySQL" if URL.startswith("mysql") else "SQLite")
    app.run(host="0.0.0.0", port=5000, debug="--debug" in sys.argv)

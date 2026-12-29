"""Small transactional SQLite waitlist with fictional attendee IDs."""
import argparse
import re
import sqlite3
from contextlib import closing


def connect(path):
    db = sqlite3.connect(path, isolation_level=None, timeout=5)
    db.row_factory = sqlite3.Row
    return db


def setup(db, capacity):
    if not 1 <= capacity <= 1000:
        raise ValueError("capacity must be 1–1000")
    db.execute("BEGIN IMMEDIATE")
    try:
        db.execute("CREATE TABLE IF NOT EXISTS settings (id INTEGER PRIMARY KEY CHECK(id=1), capacity INTEGER NOT NULL CHECK(capacity BETWEEN 1 AND 1000))")
        db.execute("CREATE TABLE IF NOT EXISTS seats (seq INTEGER PRIMARY KEY, attendee TEXT UNIQUE NOT NULL, status TEXT NOT NULL CHECK(status IN ('seated','waiting')))")
        if db.execute("SELECT 1 FROM settings").fetchone():
            raise ValueError("already initialized")
        db.execute("INSERT INTO settings VALUES (1, ?)", (capacity,))
        db.commit()
    except BaseException:
        db.rollback()
        raise


def apply(db, action, attendee):
    if action not in ("join", "cancel"):
        raise ValueError("unknown action")
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,31}", attendee):
        raise ValueError("use a synthetic ID of 1–32 lowercase letters, digits or hyphens")
    db.execute("BEGIN IMMEDIATE")
    try:
        capacity = db.execute("SELECT capacity FROM settings WHERE id=1").fetchone()[0]
        row = db.execute("SELECT status FROM seats WHERE attendee=?", (attendee,)).fetchone()
        if action == "join":
            if row:
                result = row[0]
            else:
                count = db.execute("SELECT count(*) FROM seats WHERE status='seated'").fetchone()[0]
                result = "seated" if count < capacity else "waiting"
                db.execute("INSERT INTO seats(attendee,status) VALUES (?,?)", (attendee, result))
        elif not row:
            result = "not registered"
        else:
            db.execute("DELETE FROM seats WHERE attendee=?", (attendee,))
            result = "cancelled"
            if row[0] == "seated":
                next_up = db.execute("SELECT seq,attendee FROM seats WHERE status='waiting' ORDER BY seq LIMIT 1").fetchone()
                if next_up:
                    db.execute("UPDATE seats SET status='seated' WHERE seq=?", (next_up[0],))
                    result += "; promoted " + next_up[1]
        db.commit()
        return result
    except BaseException:
        db.rollback()
        raise


def roster(db):
    return [tuple(r) for r in db.execute("SELECT attendee,status FROM seats ORDER BY seq")]


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("db")
    sub = p.add_subparsers(dest="action",required=True)
    sub.add_parser("init").add_argument("capacity",type=int)
    for name in ("join","cancel"):
        sub.add_parser(name).add_argument("attendee")
    sub.add_parser("show")
    args = p.parse_args(argv)
    try:
        with closing(connect(args.db)) as db:
            if args.action == "init":
                setup(db, args.capacity)
                print("initialized")
            elif args.action == "show":
                for attendee,status in roster(db):
                    print(f"{attendee}\t{status}")
            else:
                print(apply(db, args.action, args.attendee))
    except (ValueError, sqlite3.Error) as exc:
        p.exit(2, "Error: " + str(exc) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

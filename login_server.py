
"""
login_server.py - the vulnerable Session 16 login as a tiny web page,
so sqlmap can confirm the line checker.py flags can really be exploited.

Runs ONLY on 127.0.0.1 (this computer). For testing on my own machine only.

Usage:  python3 login_server.py          (vulnerable version)

        python3 login_server.py fixed    (fixed version)

Then:   http://127.0.0.1:8000/login?name=alice&pw=a1


"""

import sqlite3
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse, parse_qs

# Same three users as Session 16

conn = sqlite3.connect(":memory:", check_same_thread=False)
conn.execute("CREATE TABLE users (id INTEGER, name TEXT, pw TEXT)")
conn.executemany("INSERT INTO users VALUES (?, ?, ?)",
                 [(1, "alice", "a1"), (2, "bob", "b2"), (3, "carol", "c3")])


FIXED = len(sys.argv) > 1 and sys.argv[1] == "fixed"


def login(name, pw):
    if FIXED:
        # The fixed line, with ? placeholders (checker.py says SAFE)

        sql = "SELECT id, name FROM users WHERE name = ? AND pw = ?"
        return conn.execute(sql, (name, pw)).fetchall()
    # The vulnerable line that checker.py flags as RISKY.
    sql = "SELECT id, name FROM users WHERE name = '" + name + "' AND pw = '" + pw + "'"
    return conn.execute(sql).fetchall()


class Handler(BaseHTTPRequestHandler):

    def do_GET(self):
        args = parse_qs(urlparse(self.path).query)
        name = args.get("name", [""])[0]
        pw = args.get("pw", [""])[0]

        try:
            rows = login(name, pw)
            body = "Welcome " + ", ".join(r[1] for r in rows) if rows else "Login failed"
        except sqlite3.Error:
            body = "Login failed"
        self.send_response(200)
        self.send_header("Content-Type", "text/plain")
        self.end_headers()
        self.wfile.write(body.encode())


print(("Fixed" if FIXED else "Vulnerable")

      + " login running on http://127.0.0.1:8000 (Ctrl+C to stop)")

HTTPServer(("127.0.0.1", 8000), Handler).serve_forever()

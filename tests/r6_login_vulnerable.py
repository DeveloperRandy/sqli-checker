import sqlite3
conn = sqlite3.connect(":memory:")
conn.execute("CREATE TABLE users (id INTEGER, name TEXT, pw TEXT)")
conn.executemany("INSERT INTO users VALUES (?, ?, ?)",
                 [(1, "alice", "a1"), (2, "bob", "b2"), (3, "carol", "c3")])


def login(name, pw):
    sql = "SELECT id, name FROM users WHERE name = '" + name + "' AND pw = '" + pw + "'"
    return conn.execute(sql).fetchall()

print("correct:", login("alice", "a1"))
print("wrong:", login("alice", "nope"))
print("injection:", login("alice", "' OR '1'='1"))



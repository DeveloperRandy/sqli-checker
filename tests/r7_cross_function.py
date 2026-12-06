import sqlite3
conn = sqlite3.connect(":memory:")

def build_query(name):
    return "SELECT * FROM users WHERE name = '" + name + "'"

def find_user(name):
    sql = build_query(name)
    return conn.execute(sql).fetchall()

find_user(input("Name: "))

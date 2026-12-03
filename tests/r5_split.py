import sqlite3
conn = sqlite3.connect(":memory:")
name = input("Name: ")
sql = "SELECT * FROM users WHERE name = '" + name + "'"
print("Looking up user...")
conn.execute(sql)

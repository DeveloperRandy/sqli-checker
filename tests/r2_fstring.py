import sqlite3
conn = sqlite3.connect(":memory:")
name = input("Name: ")
conn.execute(f"SELECT * FROM users WHERE name = '{name}'") 

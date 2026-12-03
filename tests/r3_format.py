import sqlite3
conn = sqlite3.connect(":memory:")
name = input("Name: ")
conn.execute("SELECT * FROM users WHERE name = '{}'".format(name)) 

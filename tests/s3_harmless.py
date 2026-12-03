import sqlite3
conn = sqlite3.connect(":memory:")
name = input("Name: ")
print("SELECT * FROM users WHERE name = '" + name + "'") 

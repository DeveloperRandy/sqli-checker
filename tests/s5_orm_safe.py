from sqlalchemy import create_engine, text
engine = create_engine("sqlite:///:memory:")
name = input("Name: ")
with engine.connect() as conn:
    conn.execute(text("SELECT * FROM users WHERE name = :name"), {"name": name})

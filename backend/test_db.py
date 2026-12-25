
from database import database

try:
    database.command("ping")
    print("Traceon database is working!")
except Exception as e:
    print("Database connection failed:", e)

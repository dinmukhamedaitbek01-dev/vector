import psycopg2
from functools import lru_cache

@lru_cache(None)
def get_conn():
    return psycopg2.connect(
        host="localhost",
        database="mydb",
        user="myuser",
        password="mypassword"
    )

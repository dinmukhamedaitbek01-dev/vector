import psycopg2
import bcrypt

conn = psycopg2.connect(host="localhost", database="mydb", user="myuser", password="mypassword")

print("=== Создание пользователя ===")
username = input("Логин: ").strip()
full_name = input("Полное имя: ").strip()
password = input("Пароль: ").strip()

password_hash = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()

with conn.cursor() as cur:
    cur.execute(
        "INSERT INTO users (username, password_hash, full_name) VALUES (%s, %s, %s) ON CONFLICT (username) DO UPDATE SET password_hash=%s, full_name=%s",
        (username, password_hash, full_name, password_hash, full_name)
    )
    conn.commit()

print(f"\n✅ Пользователь '{username}' создан!")
conn.close()

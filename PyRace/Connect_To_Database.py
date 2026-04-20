import pyodbc
import hashlib
import os

SERVER_NAME = r"DANSLAPTOP\SQLEXPRESS"
DATABASE_NAME = "PyRaceDB"


def get_connection():
    try:
        conn = pyodbc.connect(
            "DRIVER={ODBC Driver 17 for SQL Server};"
            f"SERVER={SERVER_NAME};"
            f"DATABASE={DATABASE_NAME};"
            "Trusted_Connection=yes;"
        )
        return conn
    except Exception as e:
        print("DATABASE CONNECTION ERROR:")
        print(e)
        return None


def hash_password(password, salt=None):
    if salt is None:
        salt = os.urandom(16)

    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        100000
    )
    return salt, password_hash


def create_user(username, password):
    conn = get_connection()
    if conn is None:
        return False, "Database connection failed"

    try:
        cursor = conn.cursor()

        cursor.execute("SELECT UserID FROM dbo.Users WHERE Username = ?", (username,))
        existing_user = cursor.fetchone()

        if existing_user:
            conn.close()
            return False, "Username already exists"

        salt, password_hash = hash_password(password)

        cursor.execute("""
            INSERT INTO dbo.Users (Username, PasswordHash, Salt)
            VALUES (?, ?, ?)
        """, (username, pyodbc.Binary(password_hash), pyodbc.Binary(salt)))

        conn.commit()
        conn.close()
        return True, "Account created successfully"

    except Exception as e:
        print("CREATE USER ERROR:")
        print(e)
        if conn:
            conn.rollback()
            conn.close()
        return False, f"Error creating account: {e}"


def authenticate_user(username, password):
    conn = get_connection()
    if conn is None:
        return False

    try:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT PasswordHash, Salt
            FROM dbo.Users
            WHERE Username = ?
        """, (username,))

        row = cursor.fetchone()
        conn.close()

        if not row:
            return False

        stored_hash = bytes(row[0])
        stored_salt = bytes(row[1])

        _, new_hash = hash_password(password, stored_salt)
        return new_hash == stored_hash

    except Exception as e:
        print("AUTHENTICATE USER ERROR:")
        print(e)
        if conn:
            conn.close()
        return False


def save_race_result(username, map_name, finish_time):
    conn = get_connection()
    if conn is None:
        return False

    try:
        cursor = conn.cursor()

        cursor.execute("SELECT UserID FROM dbo.Users WHERE Username = ?", (username,))
        row = cursor.fetchone()
        if not row:
            conn.close()
            return False

        user_id = row[0]

        cursor.execute("""
            INSERT INTO dbo.RaceResults (UserID, MapName, FinishTime)
            VALUES (?, ?, ?)
        """, (user_id, map_name, float(finish_time)))

        conn.commit()
        conn.close()
        return True

    except Exception as e:
        print("SAVE RACE RESULT ERROR:")
        print(e)
        if conn:
            conn.rollback()
            conn.close()
        return False


def get_leaderboard_rows(map_name, limit=10):
    conn = get_connection()
    if conn is None:
        return []

    try:
        cursor = conn.cursor()

        cursor.execute(f"""
            SELECT TOP {int(limit)} Username, BestTime
            FROM dbo.vBestTimes
            WHERE MapName = ?
            ORDER BY BestTime ASC, Username ASC
        """, (map_name,))

        raw_rows = cursor.fetchall()
        conn.close()

        rows = []
        for row in raw_rows:
            rows.append({
                "username": str(row.Username),
                "best_time": float(row.BestTime)
            })

        return rows

    except Exception as e:
        print("LEADERBOARD ERROR:")
        print(e)
        if conn:
            conn.close()
        return []
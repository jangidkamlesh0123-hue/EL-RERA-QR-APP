import os
import sqlite3


BASE_DIR = os.path.dirname(
    os.path.abspath(__file__)
)

DATABASE_PATH = os.path.join(
    BASE_DIR,
    "database.db"
)


def get_connection():

    connection = sqlite3.connect(
        DATABASE_PATH,
        check_same_thread=False,
    )

    connection.row_factory = sqlite3.Row

    return connection


def create_tables():

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS certificates (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                certificate_id TEXT UNIQUE NOT NULL,
                intern_name TEXT NOT NULL,
                college_name TEXT NOT NULL,
                internship_role TEXT NOT NULL,
                start_date TEXT NOT NULL,
                end_date TEXT NOT NULL,
                total_hours INTEGER NOT NULL,
                issue_date TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
            """
        )

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS interns (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                certificate_id TEXT UNIQUE NOT NULL,
                intern_name TEXT NOT NULL,
                college_name TEXT NOT NULL,
                internship_role TEXT NOT NULL,
                start_date TEXT NOT NULL,
                end_date TEXT NOT NULL,
                total_hours INTEGER NOT NULL
            )
            """
        )

        connection.commit()

    finally:

        connection.close()


def add_certificate(
    certificate_id,
    intern_name,
    college_name,
    internship_role,
    start_date,
    end_date,
    total_hours,
    issue_date,
):

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute(
            """
            INSERT INTO certificates (
                certificate_id,
                intern_name,
                college_name,
                internship_role,
                start_date,
                end_date,
                total_hours,
                issue_date
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                certificate_id,
                intern_name,
                college_name,
                internship_role,
                start_date,
                end_date,
                total_hours,
                issue_date,
            ),
        )

        connection.commit()

        return True

    finally:

        connection.close()


def get_certificate(
    certificate_id
):

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT
                certificate_id,
                intern_name,
                college_name,
                internship_role,
                start_date,
                end_date,
                total_hours,
                issue_date
            FROM certificates
            WHERE certificate_id = ?
            """,
            (
                certificate_id,
            ),
        )

        row = cursor.fetchone()

        if row:

            return dict(row)

        # Older records compatibility
        cursor.execute(
            """
            SELECT
                certificate_id,
                intern_name,
                college_name,
                internship_role,
                start_date,
                end_date,
                total_hours
            FROM interns
            WHERE certificate_id = ?
            """,
            (
                certificate_id,
            ),
        )

        row = cursor.fetchone()

        if row:

            data = dict(row)

            data["issue_date"] = ""

            return data

        return None

    finally:

        connection.close()


def get_all_certificates():

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT
                certificate_id,
                intern_name,
                college_name,
                internship_role,
                start_date,
                end_date,
                total_hours,
                issue_date,
                created_at
            FROM certificates
            ORDER BY id DESC
            """
        )

        rows = cursor.fetchall()

        return [
            dict(row)
            for row in rows
        ]

    finally:

        connection.close()

def delete_certificate(certificate_id):
    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute(
            "DELETE FROM certificates WHERE certificate_id = ?",
            (certificate_id,)
        )

        connection.commit()

        return cursor.rowcount > 0

    finally:
        connection.close()
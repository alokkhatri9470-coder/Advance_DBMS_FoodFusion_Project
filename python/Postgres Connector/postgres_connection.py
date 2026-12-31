import os
import psycopg
from dotenv import load_dotenv

load_dotenv()

def get_postgres_connection():

    try:
        connection = psycopg.connect(
            host=os.getenv("POSTGRES_HOST"),
            port=os.getenv("POSTGRES_PORT"),
            dbname=os.getenv("POSTGRES_DB"),
            user=os.getenv("POSTGRES_USER"),
            password=os.getenv("POSTGRES_PASSWORD")
        )

        print("PostgreSQL connected successfully!")

        return connection

    except Exception as error:
        print("PostgreSQL connection failed:", error)
        return None


if __name__ == "__main__":

    connection = get_postgres_connection()

    if connection:
        cursor = connection.cursor()

        cursor.execute("SELECT current_database();")

        print("Connected database:", cursor.fetchone()[0])

        cursor.close()
        connection.close()
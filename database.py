import mysql.connector

def get_connection():
    try:
        connection = mysql.connector.connect(
            host="localhost",
            user="cafe_app",
            password="project2026",
            database="cafe_management"
        )
        return connection

    except mysql.connector.Error as error:
        print("Database connection failed:", error)
        return None


if __name__ == "__main__":
    connection = get_connection()

    if connection:
        print("MySQL Connected Successfully!")
        connection.close()
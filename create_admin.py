
from database import get_connection
from werkzeug.security import generate_password_hash

username = input("Enter admin username: ")
password = input("Enter admin password: ")

hashed_password = generate_password_hash(password)

connection = get_connection()

if connection:
    cursor = connection.cursor()

    query = """
    INSERT INTO admin (username, password)
    VALUES (%s, %s)
    """

    cursor.execute(query, (username, hashed_password))
    connection.commit()

    print("Admin account created successfully!")

    cursor.close()
    connection.close()

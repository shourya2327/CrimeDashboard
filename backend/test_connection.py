import mysql.connector

conn = mysql.connector.connect(
    host="127.0.0.1",
    port=3306,
    user="root",
    password="12345",
    database="smart_crime_db"
)

if conn.is_connected():
    print("MySQL Connected Successfully!")

conn.close()
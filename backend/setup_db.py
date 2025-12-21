import sqlite3
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, 'transitmate.db')

# 1. Connect to the database (this creates the file if it doesn't exist)
# Using 'with' statement ensures the connection is closed automatically
try:
    with sqlite3.connect(DB_PATH) as conn:
        print(f"Database '{DB_PATH}' created and opened successfully.")

        # 2. Create a cursor object
        cursor = conn.cursor()

        # 3. Define and execute a SQL command to create a table
        create_table_query = '''
        CREATE TABLE IF NOT EXISTS stations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            latitude NUMBER,
            longitude NUMBER,
            city TEXT
        );
        '''
        cursor.execute(create_table_query)
        print("Table 'stations' created successfully.")

        # 4. Insert data into the table (using parameterized queries for safety)
        insert_query = '''
        INSERT INTO stations (name, latitude, longitude, city) VALUES (?, ?, ?, ?);
        '''
        stations_list = [
            ('Linz Hbf', 48.2906538496771, 14.29111079184224, 'Linz'),
            ('Linz/Donau Goethekreuzung', 48.29628862341933, 14.292134019805156, 'Linz'),
            ('Linz/Donau Bürgerstraße', 48.29851552669798, 14.291511747308935, 'Linz'),
            ('Linz/Donau Mozartkreuzung', 48.300813703233594, 14.290975305465482, 'Linz'),
            ('Linz/Donau Taubenmarkt', 48.30389680867067, 14.2884003848207, 'Linz')
        ]
        cursor.executemany(insert_query, stations_list)
        conn.commit()  # Commit the changes
        print("Record inserted successfully.")

        # 5. Optional: Query and print data to verify
        cursor.execute("SELECT * FROM stations")
        rows = cursor.fetchall()
        print("\nData in the table:")
        for row in rows:
            print(row)

except sqlite3.Error as e:
    print(f"An error occurred: {e}")

# The 'with' statement automatically handles closing the connection,
# even if errors occur.
print("\nConnection closed.")

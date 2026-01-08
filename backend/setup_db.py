import sqlite3
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, 'transitmate.db')


def init_database():
    """Initialize the database with stations table and seed data."""
    try:
        with sqlite3.connect(DB_PATH) as conn:
            print(f"Database '{DB_PATH}' created and opened successfully.")

            cursor = conn.cursor()

            # Drop existing table to recreate with new schema
            cursor.execute('DROP TABLE IF EXISTS stations')

            # Create stations table with efa_stop_id column
            create_table_query = '''
            CREATE TABLE IF NOT EXISTS stations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                latitude REAL,
                longitude REAL,
                city TEXT,
                efa_stop_id TEXT
            );
            '''
            cursor.execute(create_table_query)
            print("Table 'stations' created successfully.")

            # Insert stations with EFA stop IDs
            insert_query = '''
            INSERT INTO stations (name, latitude, longitude, city, efa_stop_id)
            VALUES (?, ?, ?, ?, ?);
            '''
            stations_list = [
                ('Linz Hbf', 48.2906538496771, 14.29111079184224, 'Linz', '60501720'),
                ('Linz/Donau Goethekreuzung', 48.29628862341933, 14.292134019805156, 'Linz', '60500990'),
                ('Linz/Donau Bürgerstraße', 48.29851552669798, 14.291511747308935, 'Linz', '60500940'),
                ('Linz/Donau Mozartkreuzung', 48.300813703233594, 14.290975305465482, 'Linz', '60501060'),
                ('Linz/Donau Taubenmarkt', 48.30389680867067, 14.2884003848207, 'Linz', '60501160')
            ]
            cursor.executemany(insert_query, stations_list)
            conn.commit()
            print(f"Inserted {len(stations_list)} stations successfully.")

            # Verify data
            cursor.execute("SELECT * FROM stations")
            rows = cursor.fetchall()
            print("\nData in the table:")
            for row in rows:
                print(row)

    except sqlite3.Error as e:
        print(f"An error occurred: {e}")

    print("\nConnection closed.")


def migrate_add_efa_stop_id():
    """Migration: Add efa_stop_id column to existing database."""
    efa_mappings = {
        'Linz Hbf': '60501720',
        'Linz/Donau Goethekreuzung': '60500990',
        'Linz/Donau Bürgerstraße': '60500940',
        'Linz/Donau Mozartkreuzung': '60501060',
        'Linz/Donau Taubenmarkt': '60501160',
    }

    try:
        with sqlite3.connect(DB_PATH) as conn:
            cursor = conn.cursor()

            # Check if column exists
            cursor.execute("PRAGMA table_info(stations)")
            columns = [col[1] for col in cursor.fetchall()]

            if 'efa_stop_id' not in columns:
                cursor.execute('ALTER TABLE stations ADD COLUMN efa_stop_id TEXT')
                print("Added efa_stop_id column.")

            # Update existing stations with EFA IDs
            for name, efa_id in efa_mappings.items():
                cursor.execute(
                    'UPDATE stations SET efa_stop_id = ? WHERE name = ?',
                    (efa_id, name)
                )

            conn.commit()
            print("Migration completed successfully.")

    except sqlite3.Error as e:
        print(f"Migration error: {e}")


if __name__ == '__main__':
    import sys

    if len(sys.argv) > 1 and sys.argv[1] == '--migrate':
        migrate_add_efa_stop_id()
    else:
        init_database()

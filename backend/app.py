from flask import Flask, jsonify
from flask_cors import CORS
import os
import sqlite3

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, 'transitmate.db')

app = Flask(__name__)
CORS(app)

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

@app.route('/')
def hello_world():
    return 'TransitMate is running successfully'

@app.route('/stations', methods=['GET'])
def get_stations():
    conn = get_db_connection()
    stations = conn.execute('SELECT * FROM stations').fetchall()
    conn.close()

    stations_list = []
    for station in stations:
        stations_list.append({
            "id": station["id"],
            "name": station["name"],
            "latitude": station["latitude"],
            "longitude": station["longitude"],
            "city": station["city"]
        })
    return jsonify(stations_list)

if __name__ == '__main__':
    app.run(debug=True)


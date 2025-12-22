from flask import Flask, jsonify, request
from flask_cors import CORS
import os
import sqlite3
import random
from math import radians, cos, sin, asin, sqrt

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, 'transitmate.db')

app = Flask(__name__)
CORS(app)

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def haversine(lat1, lon1, lat2, lon2):
    R = 6372.8
    dLat = radians(lat2 - lat1)
    dLon = radians(lon2 - lon1)
    lat1 = radians(lat1)
    lat2 = radians(lat2)
    a = sin(dLat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(dLon / 2) ** 2
    c = 2 * asin(sqrt(a))
    return R * c

#Random stations
def generate_mock_departures():
  # Linz-typische Ziele und Linien (damit es echt wirkt)
  destinations = ["Universität", "Auwiesen", "Solar City", "Hauptbahnhof", "Landgutstraße", "Fernheizkraftwerk"]
  lines = ["1", "2", "3", "4", "33", "12", "77"]

  departures = []
  # 3 zufällige Abfahrten generieren
  for _ in range(3):
    departures.append({
      "line": random.choice(lines),
      "destination": random.choice(destinations),
      "time": random.randint(1, 20)  # In 1 bis 20 Minuten
    })

  # Sortieren: Die kleinste Zeit soll oben stehen
  departures.sort(key=lambda x: x['time'])
  return departures

@app.route('/')
def hello_world():
    return 'TransitMate is running successfully'

@app.route('/api/stations', methods=['GET'])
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

@app.route('/api/nearest', methods=['GET'])
def get_nearest_station():
    lat = request.args.get('lat', type=float)
    lon = request.args.get('lon', type=float)

    if lat is None or lon is None:
        return jsonify({'error': 'Please provide both lat and lon'}), 400

    conn = get_db_connection()
    stations = conn.execute('SELECT * FROM stations').fetchall()
    conn.close()

    nearest_stations = []
    for station in stations:
        dist = haversine(station["latitude"], station["longitude"], lat, lon)
        nearest_stations.append({
            "id": station["id"],
            "name": station["name"],
            "latitude": station["latitude"],
            "longitude": station["longitude"],
            "city": station["city"],
            "distance": round(dist, 2),
            "departures": generate_mock_departures()  # <--- Hier rufen wir die Fake-Daten auf
        })

    nearest_stations = sorted(nearest_stations, key=lambda k: k['distance'])

    return jsonify(nearest_stations[:3])

if __name__ == '__main__':
    app.run(debug=True)


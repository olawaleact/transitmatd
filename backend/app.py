from flask import Flask, jsonify, request
from flask_cors import CORS
import os
import sqlite3
import logging
from math import radians, cos, sin, asin, sqrt

from efa_client import LinzEFAClient, EFAAPIError

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, 'transitmate.db')

app = Flask(__name__)
CORS(app)

# Initialize EFA client with 30-second cache
efa_client = LinzEFAClient(timeout=10, cache_ttl=30)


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


def get_departures_for_station(efa_stop_id: str, limit: int = 3) -> list:
    """Fetch real-time departures for a station."""
    if not efa_stop_id:
        return []

    try:
        departures = efa_client.get_departures(efa_stop_id, limit=limit)
        return departures
    except EFAAPIError as e:
        logger.warning(f"Failed to fetch departures for {efa_stop_id}: {e}")
        return []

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
            "city": station["city"],
            "efa_stop_id": station["efa_stop_id"]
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
            "efa_stop_id": station["efa_stop_id"],
            "distance": round(dist, 2),
            "departures": get_departures_for_station(station["efa_stop_id"], limit=3)
        })

    nearest_stations = sorted(nearest_stations, key=lambda k: k['distance'])

    return jsonify(nearest_stations[:3])


@app.route('/api/departures/<efa_stop_id>', methods=['GET'])
def get_departures(efa_stop_id: str):
    """Get real-time departures for a specific stop."""
    limit = request.args.get('limit', default=10, type=int)

    try:
        departures = efa_client.get_departures(efa_stop_id, limit=limit)
        return jsonify({
            "efa_stop_id": efa_stop_id,
            "departures": departures
        })
    except EFAAPIError as e:
        return jsonify({'error': str(e)}), 503


@app.route('/api/stops/search', methods=['GET'])
def search_stops():
    """Search for stops by name using EFA API."""
    query = request.args.get('q', '')
    if len(query) < 2:
        return jsonify({'error': 'Query must be at least 2 characters'}), 400

    try:
        stops = efa_client.find_stop(query)
        return jsonify(stops)
    except EFAAPIError as e:
        return jsonify({'error': str(e)}), 503

if __name__ == '__main__':
    app.run(debug=True)


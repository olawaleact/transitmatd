# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

TransitMate is a full-stack web application for finding nearby public transit stations and viewing real-time departure information. It features an interactive map centered on Linz, Austria with geolocation-based station search, powered by the Linz AG EFA API.

## Tech Stack

- **Frontend:** Angular 19 (standalone components), TypeScript, Leaflet for maps
- **Backend:** Flask (Python), SQLite database
- **Transit Data:** Linz AG EFA API (real-time departures)
- **API Communication:** REST with CORS enabled

## Development Commands

### Frontend (Angular)
```bash
npm start          # Start dev server on http://localhost:4200
npm run build      # Production build to dist/
npm test           # Run unit tests with Karma
```

### Backend (Flask)
```bash
pip install -r backend/requirements.txt  # Install dependencies
python backend/app.py                    # Start Flask server on http://localhost:5000
python backend/setup_db.py               # Initialize/reset database with EFA stop IDs
python backend/setup_db.py --migrate     # Add efa_stop_id to existing database
```

Both servers must run simultaneously for full functionality.

## Architecture

### Frontend-Backend Communication
- Frontend runs on port 4200, backend on port 5000
- API base URL is hardcoded in `src/app/services/station.service.ts` as `http://127.0.0.1:5000/api`
- CORS is enabled in Flask to allow cross-origin requests

### API Endpoints
- `GET /api/stations` - Returns all stations with `efa_stop_id`
- `GET /api/nearest?lat=X&lon=Y` - Returns 3 nearest stations with real-time departures
- `GET /api/departures/<efa_stop_id>` - Returns real-time departures for a specific stop
- `GET /api/stops/search?q=<query>` - Search stops by name via EFA API

### Key Files
- `src/app/app.component.ts` - Main component with map initialization and geolocation logic
- `src/app/services/station.service.ts` - HTTP service with Station/Departure interfaces
- `backend/app.py` - Flask routes, integrates EFA client for real-time data
- `backend/efa_client.py` - Linz EFA API client with caching (30s TTL)
- `backend/setup_db.py` - Database schema with EFA stop ID mappings

### EFA API Integration
- Base URL: `https://www.linzag.at/static/XML_DM_REQUEST`
- Stations are mapped to EFA stop IDs (e.g., Linz Hbf = `60501720`)
- Departures include: line, destination, countdown, scheduled/real times, platform, mode
- 30-second in-memory cache prevents excessive API calls

### Data Flow
1. User clicks "Use My Location" → Browser geolocation API
2. Frontend calls `/api/nearest` with coordinates
3. Backend calculates distances using Haversine formula
4. Backend fetches real-time departures from Linz EFA API for each station
5. Stations displayed on Leaflet map with markers and in sidebar list

## Notes

- Map defaults to Linz, Austria (48.3069, 14.2858) at zoom level 13
- Leaflet marker icons are loaded from unpkg.com CDN
- EFA stop IDs are stored in the `efa_stop_id` column of the stations table

"""
Linz EFA API Client for real-time departure information.
"""
import requests
import time
import logging
from typing import Optional, List, Dict, Any

logger = logging.getLogger(__name__)


class EFAAPIError(Exception):
    """Exception raised for EFA API errors."""
    pass


class LinzEFAClient:
    """Client for Linz AG LINIEN EFA API."""

    BASE_URL = "https://www.linzag.at/static"
    DM_ENDPOINT = "/XML_DM_REQUEST"
    STOPFINDER_ENDPOINT = "/XML_STOPFINDER_REQUEST"

    # Transport mode types from EFA
    TRANSPORT_MODES = {
        0: "train",
        1: "suburban",
        2: "subway",
        3: "city_rail",
        4: "tram",
        5: "bus",
        6: "regional_bus",
        7: "express_bus",
        8: "cable_car",
        9: "ferry",
        10: "on_demand",
    }

    def __init__(self, timeout: int = 10, cache_ttl: int = 30):
        self.timeout = timeout
        self.cache_ttl = cache_ttl
        self._cache: Dict[str, Dict[str, Any]] = {}
        self.session = requests.Session()
        self.session.headers.update({
            "Accept": "application/json",
            "User-Agent": "TransitMate/1.0"
        })

    def get_departures(
        self,
        stop_id: str,
        limit: int = 10,
        use_realtime: bool = True
    ) -> List[Dict[str, Any]]:
        """
        Fetch real-time departures for a stop.

        Args:
            stop_id: EFA stop ID (DIVA number, e.g., "60501010")
            limit: Maximum number of departures to return
            use_realtime: Whether to include real-time data

        Returns:
            List of departure dictionaries
        """
        # Check cache first
        cache_key = f"departures_{stop_id}"
        cached = self._get_cached(cache_key)
        if cached is not None:
            return cached[:limit]

        params = {
            "outputFormat": "JSON",
            "stateless": "1",
            "locationServerActive": "1",
            "type_dm": "stopID",
            "name_dm": stop_id,
            "limit": str(limit),
            "useRealtime": "1" if use_realtime else "0",
            "mode": "direct",
            "language": "de",
        }

        try:
            response = self.session.get(
                f"{self.BASE_URL}{self.DM_ENDPOINT}",
                params=params,
                timeout=self.timeout
            )
            response.raise_for_status()
            data = response.json()
            departures = self._parse_departure_response(data)

            # Cache the result
            self._set_cached(cache_key, departures)

            return departures[:limit]

        except requests.Timeout:
            logger.error(f"EFA API timeout for stop {stop_id}")
            # Return stale cache if available
            stale = self._get_cached(cache_key, ignore_ttl=True)
            if stale:
                return stale[:limit]
            raise EFAAPIError(f"Request timed out for stop {stop_id}")

        except requests.RequestException as e:
            logger.error(f"EFA API request failed: {e}")
            # Return stale cache if available
            stale = self._get_cached(cache_key, ignore_ttl=True)
            if stale:
                return stale[:limit]
            raise EFAAPIError(f"Failed to fetch departures: {e}")

    def find_stop(self, query: str, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Search for stops by name.

        Args:
            query: Stop name search query
            limit: Maximum results to return

        Returns:
            List of matching stops with their IDs
        """
        params = {
            "outputFormat": "JSON",
            "stateless": "1",
            "locationServerActive": "1",
            "type_sf": "any",
            "name_sf": query,
            "anyMaxSizeHitList": str(limit),
        }

        try:
            response = self.session.get(
                f"{self.BASE_URL}{self.STOPFINDER_ENDPOINT}",
                params=params,
                timeout=self.timeout
            )
            response.raise_for_status()
            data = response.json()
            return self._parse_stopfinder_response(data)

        except requests.RequestException as e:
            logger.error(f"Stop finder request failed: {e}")
            raise EFAAPIError(f"Failed to find stop: {e}")

    def _parse_departure_response(self, data: Dict) -> List[Dict[str, Any]]:
        """Parse and normalize EFA departure response."""
        departures = []

        departure_list = data.get("departureList")
        if not departure_list:
            return departures

        # Handle both list and single item responses
        if not isinstance(departure_list, list):
            departure_list = [departure_list]

        for dep in departure_list:
            try:
                # Get countdown (minutes until departure) - API returns as string
                countdown = int(dep.get("countdown", 0))

                # Get line information
                serving_line = dep.get("servingLine", {})

                # Get scheduled and real times
                scheduled = dep.get("dateTime", {})
                realtime = dep.get("realDateTime")

                # Determine transport mode - motType comes as string
                mot_type = int(serving_line.get("motType", 5))
                mode = self.TRANSPORT_MODES.get(mot_type, "bus")

                # Fix encoding for destination (API returns double-encoded UTF-8)
                destination = serving_line.get("direction", "")
                try:
                    destination = destination.encode('latin-1').decode('utf-8')
                except (UnicodeDecodeError, UnicodeEncodeError):
                    pass  # Keep original if decoding fails

                departures.append({
                    "line": serving_line.get("number", ""),
                    "destination": destination,
                    "time": countdown,
                    "scheduled_time": self._format_time(scheduled),
                    "real_time": self._format_time(realtime) if realtime else None,
                    "platform": dep.get("platform", ""),
                    "mode": mode,
                    "is_realtime": dep.get("realtimeTripStatus") == "MONITORED",
                })
            except Exception as e:
                logger.warning(f"Failed to parse departure: {e}")
                continue

        return departures

    def _parse_stopfinder_response(self, data: Dict) -> List[Dict[str, Any]]:
        """Parse and normalize EFA stop finder response."""
        stops = []

        # The stop finder response has different possible structures
        stop_list = data.get("stopFinder", {}).get("points", [])

        if not stop_list:
            # Try alternative path
            stop_list = data.get("locations", [])

        if not isinstance(stop_list, list):
            stop_list = [stop_list] if stop_list else []

        for stop in stop_list:
            try:
                # Handle different response formats
                if isinstance(stop, dict):
                    stop_id = stop.get("stateless") or stop.get("id", "")
                    name = stop.get("name", "")

                    # Extract coordinates if available
                    ref = stop.get("ref", {})
                    coords = ref.get("coords", "").split(",") if ref.get("coords") else []

                    stops.append({
                        "efa_stop_id": stop_id,
                        "name": name,
                        "latitude": float(coords[1]) if len(coords) >= 2 else None,
                        "longitude": float(coords[0]) if len(coords) >= 2 else None,
                        "city": stop.get("locality", "Linz"),
                    })
            except Exception as e:
                logger.warning(f"Failed to parse stop: {e}")
                continue

        return stops

    def _format_time(self, time_data: Dict) -> Optional[str]:
        """Format EFA time object to HH:MM string."""
        if not time_data:
            return None
        try:
            hour = int(time_data.get("hour", 0))
            minute = int(time_data.get("minute", 0))
            return f"{hour:02d}:{minute:02d}"
        except (ValueError, TypeError):
            return None

    def _get_cached(self, key: str, ignore_ttl: bool = False) -> Optional[Any]:
        """Get item from cache."""
        cached = self._cache.get(key)
        if not cached:
            return None

        if not ignore_ttl and (time.time() - cached["timestamp"]) > self.cache_ttl:
            return None

        return cached["data"]

    def _set_cached(self, key: str, data: Any) -> None:
        """Set item in cache."""
        self._cache[key] = {
            "data": data,
            "timestamp": time.time()
        }

    def clear_cache(self) -> None:
        """Clear the departure cache."""
        self._cache.clear()

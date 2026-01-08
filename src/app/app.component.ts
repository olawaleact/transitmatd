import {Component, OnInit} from '@angular/core';
import { RouterOutlet } from '@angular/router';
import {CommonModule} from '@angular/common';
import {Station, StationService} from './services/station.service';
import * as L from 'leaflet';

@Component({
  selector: 'app-root',
  imports: [CommonModule],
  templateUrl: './app.component.html',
  standalone: true,
  styleUrl: './app.component.css'
})
export class AppComponent implements OnInit{
  stations: Station[] = [];
  errorMsg: string = '';
  private map!: L.Map;
  private markers: L.Marker[] = [];

  constructor(private stationService: StationService) {
  }

  //Optional
  ngOnInit() {
    this.initMap(48.3069, 14.2858, 13);
    this.stationService.getStations().subscribe({
      next: (data) => {
        console.log('Data {' + data + '} has been send');
        this.stations = data;
      },
      error: (err) => {
        console.error('Loading error of stations: ', err);
      }
    })
  }

  private initMap(lat: number, lon: number, zoom: number): void {
    if (this.map) return;
    this.map = L.map('map').setView([lat, lon], zoom);

    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      maxZoom: 19,
      attribution: '© OpenStreetMap'
    }).addTo(this.map);

    this.fixMarkerIcons();
  }

  useMyLocation() {
    this.errorMsg = '';

    if (!navigator.geolocation) {
      this.errorMsg = 'Browser does not support Geolocation';
      return;
    }

    navigator.geolocation.getCurrentPosition(
      (position) => {
        const lat = position.coords.latitude;
        const lon = position.coords.longitude;
        console.log(`Location of user: ${lat}, ${lon}`);

        if (this.map) {
          this.map.setView([lat, lon], 15);
          L.circleMarker([lat, lon], { color: 'red', radius: 8 }).addTo(this.map)
            .bindPopup("You are here").openPopup();
        }

        this.stationService.getNearestStations(lat, lon).subscribe({
          next: (data) => {
            this.stations = data;
            this.addStationsToMap(data);
          },
          error: (err) => {
            console.error('Error with current position', err);
            this.errorMsg = 'Server could not be reached';
          }
        });
      },
      (error) => {
        this.errorMsg = 'Usage of location is blocked';
        console.error(error);
      }
    );
  }

  private addStationsToMap(stations: Station[]) {
    if (!this.map) return;
    this.markers.forEach(m => this.map?.removeLayer(m));
    this.markers = [];

    stations.forEach(station => {
      const marker = L.marker([station.latitude, station.longitude]);
      const popupContent = `<b>${station.name}</b><br>${station.distance ?? ''} km away`;
      marker.bindPopup(popupContent);
      marker.addTo(this.map!);
      this.markers.push(marker);
    })
  }

  private fixMarkerIcons() {
    L.Marker.prototype.options.icon = L.icon({
      iconUrl: 'https://unpkg.com/leaflet@1.7.1/dist/images/marker-icon.png',
      iconRetinaUrl: 'https://unpkg.com/leaflet@1.7.1/dist/images/marker-icon-2x.png',
      shadowUrl: 'https://unpkg.com/leaflet@1.7.1/dist/images/marker-shadow.png',
      iconSize: [25, 41],
      iconAnchor: [12, 41],
      popupAnchor: [1, -34],
      shadowSize: [41, 41]
    });
  }

  openGoogleMaps(station: Station) {
    const url = `https://www.google.com/maps/dir/?api=1&destination=${station.latitude},${station.longitude}&travelmode=walking`;
    window.open(url, '_blank');
  }
}

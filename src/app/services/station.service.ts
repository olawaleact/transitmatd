import { Injectable } from '@angular/core';
import { HttpClient} from '@angular/common/http';
import { Observable} from 'rxjs';

export interface Departure {
  line: string;
  destination: string;
  time: number;
  scheduled_time?: string;
  real_time?: string;
  platform?: string;
  mode?: string;
  is_realtime?: boolean;
}

export interface Station {
  id: number;
  name: string;
  latitude: number;
  longitude: number;
  city: string;
  efa_stop_id?: string;
  distance?: number;
  departures?: Departure[];
}

@Injectable({
  providedIn: 'root'
})
export class StationService {
  private apiUrl = 'http://127.0.0.1:5000/api';



  constructor(private http: HttpClient ) { }

  getStations(): Observable<Station[]> {
    return this.http.get<Station[]>(`${this.apiUrl}/stations`);
  }

  getNearestStations(lat: number, lon: number): Observable<Station[]> {
    return this.http.get<Station[]>(
      `${this.apiUrl}/nearest?lat=${lat}&lon=${lon}`
    );
  }
}

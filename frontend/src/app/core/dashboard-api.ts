import { HttpClient, HttpParams } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { firstValueFrom } from 'rxjs';

import { Paged, Participation, RankingItem, StatusCounts } from './api.types';

const DASHBOARD = '/api/v1/dashboard';

/** The Management dashboard (contracts/api.md, "Painel da Gestão"). */
@Injectable({ providedIn: 'root' })
export class DashboardApi {
  private readonly http = inject(HttpClient);

  ranking(limit: number, offset: number): Promise<Paged<RankingItem>> {
    const params = new HttpParams().set('limit', limit).set('offset', offset);
    return firstValueFrom(this.http.get<Paged<RankingItem>>(`${DASHBOARD}/ranking`, { params }));
  }

  statusCounts(): Promise<StatusCounts> {
    return firstValueFrom(this.http.get<StatusCounts>(`${DASHBOARD}/status-counts`));
  }

  /** Both dates as YYYY-MM-DD, both days included. */
  participation(from: string, to: string): Promise<Participation> {
    const params = new HttpParams().set('from', from).set('to', to);
    return firstValueFrom(this.http.get<Participation>(`${DASHBOARD}/participation`, { params }));
  }
}

import { HttpClient, HttpParams } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { firstValueFrom } from 'rxjs';

import {
  IdeaComment,
  IdeaDetail,
  IdeaStatus,
  Paged,
  Person,
  RoleName,
  StatusChange,
} from './api.types';

const API = '/api/v1';

/** Curation and moderation by the Laboratório (contracts/api.md, "Curadoria e moderação"). */
@Injectable({ providedIn: 'root' })
export class CurationApi {
  private readonly http = inject(HttpClient);

  /**
   * The confirmation is asked by the interface before calling this (FR-072). `asRole` is the role
   * recorded for someone with both; without it, the Laboratório's (FR-087).
   */
  transition(id: string, toStatus: IdeaStatus, asRole?: 'LAB' | 'MANAGEMENT'): Promise<IdeaDetail> {
    const body = asRole ? { to_status: toStatus, as_role: asRole } : { to_status: toStatus };
    return firstValueFrom(this.http.post<IdeaDetail>(`${API}/ideas/${id}/transitions`, body));
  }

  revert(id: string, justification: string): Promise<IdeaDetail> {
    return firstValueFrom(
      this.http.post<IdeaDetail>(`${API}/ideas/${id}/transitions/revert`, { justification }),
    );
  }

  history(id: string): Promise<StatusChange[]> {
    return firstValueFrom(this.http.get<StatusChange[]>(`${API}/ideas/${id}/status-history`));
  }

  hideIdea(id: string, justification: string): Promise<IdeaDetail> {
    return firstValueFrom(this.http.post<IdeaDetail>(`${API}/ideas/${id}/hide`, { justification }));
  }

  restoreIdea(id: string, justification: string | null): Promise<IdeaDetail> {
    return firstValueFrom(
      this.http.post<IdeaDetail>(`${API}/ideas/${id}/restore`, { justification }),
    );
  }

  hideComment(id: string, justification: string): Promise<IdeaComment> {
    return firstValueFrom(
      this.http.post<IdeaComment>(`${API}/comments/${id}/hide`, { justification }),
    );
  }

  restoreComment(id: string, justification: string | null): Promise<IdeaComment> {
    return firstValueFrom(
      this.http.post<IdeaComment>(`${API}/comments/${id}/restore`, { justification }),
    );
  }
}

/** The Laboratório and Management roles (FR-004, FR-005). */
@Injectable({ providedIn: 'root' })
export class RolesApi {
  private readonly http = inject(HttpClient);

  /** Active people who have signed in at least once, by name or login. */
  search(q: string): Promise<Paged<Person>> {
    const params = new HttpParams().set('q', q).set('limit', 20);
    return firstValueFrom(this.http.get<Paged<Person>>(`${API}/users`, { params }));
  }

  /** Current members, deactivated ones included. */
  members(role: RoleName): Promise<Person[]> {
    return firstValueFrom(this.http.get<Person[]>(`${API}/roles/${role}`));
  }

  grant(role: RoleName, userId: string): Promise<Person> {
    return firstValueFrom(this.http.post<Person>(`${API}/roles/${role}`, { user_id: userId }));
  }

  revoke(role: RoleName, userId: string): Promise<null> {
    return firstValueFrom(this.http.delete<null>(`${API}/roles/${role}/${userId}`));
  }
}

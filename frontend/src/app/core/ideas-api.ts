import { HttpClient, HttpErrorResponse, HttpParams } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { firstValueFrom } from 'rxjs';

import {
  AiEvaluation,
  AttachmentCreated,
  EvaluationCancelled,
  IdeaComment,
  IdeaDetail,
  IdeaStatus,
  IdeaSummary,
  Paged,
  Voter,
  VoteResult,
} from './api.types';

const IDEAS = '/api/v1/ideas';
const PAGE = '?limit=100'; // the largest the API gives, for the lists without pages

/** What the catalog asks for (FR-051 to FR-053). Empty text and status mean no filter. */
export interface CatalogQuery {
  q: string;
  status: IdeaStatus | '';
  sort: 'published' | 'rating';
  /** Only the Laboratório may ask for it (FR-050). */
  include_hidden: boolean;
  limit: number;
  offset: number;
}

export interface IdeaText {
  title: string;
  description: string;
}

/** Ideas, attachments and AI evaluation (contracts/api.md). */
@Injectable({ providedIn: 'root' })
export class IdeasApi {
  private readonly http = inject(HttpClient);

  catalog(query: CatalogQuery): Promise<Paged<IdeaSummary>> {
    let params = new HttpParams()
      .set('sort', query.sort)
      .set('limit', query.limit)
      .set('offset', query.offset);
    if (query.q) {
      params = params.set('q', query.q);
    }
    if (query.status) {
      params = params.set('status', query.status);
    }
    if (query.include_hidden) {
      params = params.set('include_hidden', true);
    }
    return firstValueFrom(this.http.get<Paged<IdeaSummary>>(IDEAS, { params }));
  }

  mine(): Promise<Paged<IdeaSummary>> {
    return firstValueFrom(this.http.get<Paged<IdeaSummary>>(`${IDEAS}/mine${PAGE}`));
  }

  get(id: string): Promise<IdeaDetail> {
    return firstValueFrom(this.http.get<IdeaDetail>(`${IDEAS}/${id}`));
  }

  create(text: IdeaText): Promise<IdeaDetail> {
    return firstValueFrom(this.http.post<IdeaDetail>(IDEAS, text));
  }

  update(id: string, text: IdeaText): Promise<IdeaDetail & EvaluationCancelled> {
    return firstValueFrom(
      this.http.patch<IdeaDetail & EvaluationCancelled>(`${IDEAS}/${id}`, text),
    );
  }

  delete(id: string): Promise<null> {
    return firstValueFrom(this.http.delete<null>(`${IDEAS}/${id}`));
  }

  publish(id: string): Promise<IdeaDetail> {
    return firstValueFrom(this.http.post<IdeaDetail>(`${IDEAS}/${id}/publish`, null));
  }

  attach(id: string, file: File): Promise<AttachmentCreated> {
    const body = new FormData();
    body.append('file', file);
    return firstValueFrom(this.http.post<AttachmentCreated>(`${IDEAS}/${id}/attachments`, body));
  }

  detach(id: string, attachmentId: string): Promise<EvaluationCancelled> {
    return firstValueFrom(
      this.http.delete<EvaluationCancelled>(`${IDEAS}/${id}/attachments/${attachmentId}`),
    );
  }

  /** One to five stars; sending the same again changes nothing. */
  vote(id: string, stars: number): Promise<VoteResult> {
    return firstValueFrom(this.http.put<VoteResult>(`${IDEAS}/${id}/vote`, { stars }));
  }

  voters(id: string): Promise<Paged<Voter>> {
    return firstValueFrom(this.http.get<Paged<Voter>>(`${IDEAS}/${id}/voters${PAGE}`));
  }

  /** The whole discussion, as a tree, oldest first. */
  comments(id: string): Promise<IdeaComment[]> {
    return firstValueFrom(this.http.get<IdeaComment[]>(`${IDEAS}/${id}/comments`));
  }

  comment(id: string, text: string, parentId: string | null): Promise<IdeaComment> {
    return firstValueFrom(
      this.http.post<IdeaComment>(`${IDEAS}/${id}/comments`, { text, parent_id: parentId }),
    );
  }

  /** The most recent one, or null. */
  evaluation(id: string): Promise<AiEvaluation | null> {
    return firstValueFrom(this.http.get<AiEvaluation | null>(`${IDEAS}/${id}/ai-evaluation`));
  }

  /** The only call that sends content to the AI (FR-015). */
  requestEvaluation(id: string): Promise<AiEvaluation> {
    return firstValueFrom(this.http.post<AiEvaluation>(`${IDEAS}/${id}/ai-evaluation`, null));
  }
}

export function isNotFound(error: unknown): boolean {
  return error instanceof HttpErrorResponse && error.status === 404;
}

/** The message of the API, or one for what did not come from it. */
export function errorMessage(error: unknown): string {
  if (error instanceof HttpErrorResponse) {
    if (typeof error.error?.message === 'string') {
      return error.error.message;
    }
    if (error.status === 401) {
      return 'Sua sessão terminou. Entre de novo e repita a ação.';
    }
    if (error.status === 413) {
      return 'O arquivo é grande demais.';
    }
    if (error.status === 0) {
      return 'Não foi possível falar com o catálogo. Confira sua conexão e tente de novo.';
    }
  }
  return 'Algo deu errado do nosso lado. Tente de novo em instantes.';
}

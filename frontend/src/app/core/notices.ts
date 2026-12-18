import { Injectable } from '@angular/core';

export const EVALUATION_CANCELLED =
  'O pedido de avaliação da IA foi cancelado, porque a ideia mudou antes de a avaliação começar. ' +
  'Nada foi enviado. Se quiser, peça de novo.';

/** Messages that one page leaves for the next one; kept in memory only. */
@Injectable({ providedIn: 'root' })
export class Notices {
  private pending: string[] = [];

  set(messages: string[]): void {
    this.pending = messages;
  }

  take(): string[] {
    const messages = this.pending;
    this.pending = [];
    return messages;
  }
}

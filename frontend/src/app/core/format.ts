import { IdeaStatus } from './api.types';

export const STATUS_LABELS: Record<IdeaStatus, string> = {
  DRAFT: 'Rascunho',
  IN_REVIEW: 'Em avaliação',
  REVIEW_CLOSED: 'Avaliação encerrada',
  SENT_TO_MANAGEMENT: 'Levada à gestão',
  PRIORITIZED: 'Priorizada',
  IN_EXECUTION: 'Em execução',
  IMPLEMENTED: 'Implantada',
  ARCHIVED: 'Arquivada',
};

const DATE = new Intl.DateTimeFormat('pt-BR', { timeZone: 'America/Fortaleza' });
const NUMBER = new Intl.NumberFormat('pt-BR', { maximumFractionDigits: 1 });

export function formatDate(iso: string): string {
  return DATE.format(new Date(iso));
}

/** Whole KB, at least 1, below 1000 KB; from there on, MB with one decimal at most (D-30). */
export function formatSize(bytes: number): string {
  const kilobytes = Math.max(Math.round(bytes / 1024), 1);
  return kilobytes < 1000 ? `${kilobytes} KB` : `${NUMBER.format(bytes / 1024 / 1024)} MB`;
}

const AVERAGE = new Intl.NumberFormat('pt-BR', {
  minimumFractionDigits: 1,
  maximumFractionDigits: 1,
});

export function formatAverage(value: number): string {
  return AVERAGE.format(value);
}

const COUNT = new Intl.NumberFormat('pt-BR');

export function formatNumber(value: number): string {
  return COUNT.format(value);
}

/** "1 voto", "1.202 votos": the number with the word that agrees with it (D-92). */
export function formatCount(value: number, singular: string, plural: string): string {
  return `${formatNumber(value)} ${value === 1 ? singular : plural}`;
}

export function formatVotes(count: number): string {
  return formatCount(count, 'voto', 'votos');
}

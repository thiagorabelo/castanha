import { HttpTestingController, TestRequest } from '@angular/common/http/testing';
import { ComponentFixture, TestBed } from '@angular/core/testing';

import { AiEvaluation, Attachment, IdeaDetail, IdeaSummary } from '../app/core/api.types';

export function ideaSummary(overrides: Partial<IdeaSummary> = {}): IdeaSummary {
  return {
    id: 'i1',
    title: 'Painel de filas',
    status: 'DRAFT',
    published_at: null,
    average: null,
    vote_count: 0,
    author: null,
    is_hidden: false,
    ...overrides,
  };
}

/** A draft as its author sees it. */
export function ideaDetail(overrides: Partial<IdeaDetail> = {}): IdeaDetail {
  return {
    ...ideaSummary(),
    description: 'Mostra a espera.',
    attachments: [],
    voting_open: false,
    discussion_open: false,
    editable: true,
    content_version: 1,
    my_vote: null,
    can_vote: false,
    vote_block_reason: 'VOTING_CLOSED',
    allowed_transitions: [],
    can_revert: false,
    can_prioritize: false,
    ...overrides,
  };
}

export function attachment(overrides: Partial<Attachment> = {}): Attachment {
  return {
    id: 'a1',
    name: 'proposta.pdf',
    kind: 'PDF',
    mime_type: 'application/pdf',
    size_bytes: 1048576,
    metadata_stripped: true,
    download_url: '/api/v1/attachments/a1/download',
    ...overrides,
  };
}

export function evaluation(overrides: Partial<AiEvaluation> = {}): AiEvaluation {
  return {
    status: 'PENDING',
    cost_score: null,
    feasibility_score: null,
    execution_score: null,
    suggestions: null,
    skipped_attachments: [],
    outdated: false,
    requested_at: '2026-12-18T10:00:00Z',
    completed_at: null,
    disclaimer: 'Avaliação gerada automaticamente por IA; é apenas uma orientação.',
    ...overrides,
  };
}

/** Waits for the next request, because the pages work with promises. */
export function nextRequest(method: string, path: string): Promise<TestRequest> {
  const backend = TestBed.inject(HttpTestingController);
  return vi.waitFor(() => backend.expectOne({ method, url: `/api/v1${path}` }));
}

/** Lets the promises that follow an answer run and the page be updated. */
export async function settle(fixture: ComponentFixture<unknown>): Promise<void> {
  for (let turn = 0; turn < 10; turn++) {
    await Promise.resolve();
  }
  await fixture.whenStable();
}

export function textOf(page: HTMLElement): string {
  return page.textContent!.replace(/\s+/g, ' ').trim();
}

export function buttonNamed(page: HTMLElement, name: string): HTMLButtonElement {
  const button = [...page.querySelectorAll('button')].find((item) => textOf(item).includes(name));
  if (!button) {
    throw new Error(`no button named "${name}"`);
  }
  return button;
}

export function choose(page: HTMLElement, ...files: File[]): void {
  const input = page.querySelector<HTMLInputElement>('input[type=file]')!;
  Object.defineProperty(input, 'files', { value: files, configurable: true });
  input.dispatchEvent(new Event('change'));
}

export function fileOf(name: string, type: string, size = 10): File {
  const file = new File(['x'], name, { type });
  Object.defineProperty(file, 'size', { value: size });
  return file;
}

import { TestBed } from '@angular/core/testing';

import { textOf } from '../../testing/ideas';
import { IdeaStatus } from '../core/api.types';
import { ProgressSteps } from './progress-steps';

describe('ProgressSteps (D-68)', () => {
  async function render(status: IdeaStatus) {
    const fixture = TestBed.createComponent(ProgressSteps);
    fixture.componentRef.setInput('status', status);
    await fixture.whenStable();
    return fixture.nativeElement as HTMLElement;
  }

  it.each<[IdeaStatus, number]>([
    ['IN_REVIEW', 1],
    ['REVIEW_CLOSED', 2],
    ['SENT_TO_MANAGEMENT', 3],
    ['PRIORITIZED', 4],
    ['IN_EXECUTION', 5],
    ['IMPLEMENTED', 6],
  ])('%s is the step %s of 6, in words', async (status, step) => {
    const page = await render(status);
    expect(textOf(page)).toBe(`Etapa ${step} de 6`);
    expect(page.querySelectorAll('[data-step]')).toHaveLength(6);
    expect(page.querySelectorAll('[data-step=done]')).toHaveLength(step);
  });

  it.each<IdeaStatus>(['ARCHIVED', 'DRAFT'])(
    '%s has no step, so nothing is shown',
    async (status) => {
      const page = await render(status);
      expect(textOf(page)).toBe('');
      expect(page.querySelector('*')).toBeNull();
    },
  );

  it('hides the drawing from the screen reader, and has no list', async () => {
    const page = await render('PRIORITIZED');
    page.querySelectorAll('[data-step]').forEach((step) => {
      expect(step.closest('[aria-hidden=true]')).not.toBeNull();
    });
    expect(page.querySelector('ul, ol, li, [role=list], [role=listitem]')).toBeNull();
  });
});

import { TestBed } from '@angular/core/testing';

import { textOf } from '../../testing/ideas';
import { ScoreBadge } from './score-badge';

describe('ScoreBadge (D-16)', () => {
  /** What is seen and what the screen reader hears, apart. */
  async function render(average: number | null, votes: number) {
    const fixture = TestBed.createComponent(ScoreBadge);
    fixture.componentRef.setInput('average', average);
    fixture.componentRef.setInput('votes', votes);
    await fixture.whenStable();
    const without = (selector: string) => {
      const copy = (fixture.nativeElement as HTMLElement).cloneNode(true) as HTMLElement;
      copy.querySelectorAll(selector).forEach((element) => element.remove());
      return textOf(copy);
    };
    return { seen: without('.sr-only'), heard: without('[aria-hidden=true]') };
  }

  it('shows the average and the votes, and says "Nota" only to the screen reader', async () => {
    const { seen, heard } = await render(4.7, 132);
    expect(seen).toBe('4,7 132 votos');
    expect(heard).toBe('Nota 4,7 de 5 132 votos');
  });

  it('keeps the decimal place of a whole average', async () => {
    const { seen, heard } = await render(4, 1);
    expect(seen).toBe('4,0 1 voto');
    expect(heard).toBe('Nota 4,0 de 5 1 voto');
  });

  it('uses the thousands separator in the votes (D-92)', async () => {
    const { seen, heard } = await render(4.7, 1202);
    expect(seen).toContain('1.202 votos');
    expect(heard).toContain('1.202 votos');
  });

  it('says only "Sem avaliações" without an average', async () => {
    expect(await render(null, 0)).toEqual({ seen: 'Sem avaliações', heard: 'Sem avaliações' });
  });
});

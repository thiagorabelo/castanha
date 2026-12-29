import { TestBed } from '@angular/core/testing';

import { IdeaStatus } from '../core/api.types';
import { STATUS_LABELS } from '../core/format';
import { StatusBadge } from './status-badge';

describe('StatusBadge', () => {
  it.each(Object.entries(STATUS_LABELS) as [IdeaStatus, string][])(
    'writes %s as "%s", so the color only reinforces it',
    async (status, label) => {
      const fixture = TestBed.createComponent(StatusBadge);
      fixture.componentRef.setInput('status', status);
      await fixture.whenStable();
      const page = fixture.nativeElement as HTMLElement;
      expect(page.querySelector('strong')!.textContent!.trim()).toBe(label);
      expect(page.textContent!.trim()).toBe(label);
    },
  );
});

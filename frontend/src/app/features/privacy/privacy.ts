import { Component, inject } from '@angular/core';

import { SessionService } from '../../core/session';

/** Privacy page, open without login (FR-100, FR-102, FR-107). */
@Component({
  selector: 'app-privacy',
  templateUrl: './privacy.html',
})
export class Privacy {
  protected readonly config = inject(SessionService).config;
}

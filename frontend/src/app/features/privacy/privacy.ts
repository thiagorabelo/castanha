import { Component, inject } from '@angular/core';

import { SessionService } from '../../core/session';
import { PageBand } from '../../shared/page-band/page-band';

/** Privacy page, open without login (FR-100, FR-102, FR-107). */
@Component({
  selector: 'app-privacy',
  imports: [PageBand],
  templateUrl: './privacy.html',
})
export class Privacy {
  protected readonly config = inject(SessionService).config;
}

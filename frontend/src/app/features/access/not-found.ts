import { Component } from '@angular/core';
import { RouterLink } from '@angular/router';

import { PageBand } from '../../shared/page-band/page-band';

@Component({
  selector: 'app-not-found',
  imports: [PageBand, RouterLink],
  template: `
    <app-page-band heading="Página não encontrada" current="Página não encontrada" />
    <div class="wrap pt-6 pb-14">
      <p>O endereço pode ter mudado ou sido digitado com erro.</p>
      <p><a routerLink="/ideias">Voltar ao catálogo</a></p>
    </div>
  `,
})
export class NotFound {}

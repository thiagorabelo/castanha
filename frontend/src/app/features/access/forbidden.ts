import { Component } from '@angular/core';
import { RouterLink } from '@angular/router';

import { PageBand } from '../../shared/page-band/page-band';
import { AccessPanel } from './access-panel';

@Component({
  selector: 'app-forbidden',
  imports: [AccessPanel, PageBand, RouterLink],
  template: `
    <app-page-band heading="Página restrita" current="Página restrita" />
    <app-access-panel>
      <p>Seu perfil não dá acesso a esta página.</p>
      <p class="mt-6"><a class="button" routerLink="/ideias">Voltar ao catálogo</a></p>
    </app-access-panel>
  `,
})
export class Forbidden {}

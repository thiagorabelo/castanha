import { Component } from '@angular/core';
import { RouterLink } from '@angular/router';

@Component({
  selector: 'app-not-found',
  imports: [RouterLink],
  template: `
    <h1>Página não encontrada</h1>
    <p>O endereço pode ter mudado ou sido digitado com erro.</p>
    <p><a routerLink="/ideias">Voltar ao catálogo</a></p>
  `,
})
export class NotFound {}

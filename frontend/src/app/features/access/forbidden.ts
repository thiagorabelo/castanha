import { Component } from '@angular/core';
import { RouterLink } from '@angular/router';

@Component({
  selector: 'app-forbidden',
  imports: [RouterLink],
  template: `
    <h1>Página restrita</h1>
    <p>Seu perfil não dá acesso a esta página.</p>
    <p><a routerLink="/ideias">Voltar ao catálogo</a></p>
  `,
})
export class Forbidden {}

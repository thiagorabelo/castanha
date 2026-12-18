import { Routes } from '@angular/router';

import { authGuard, dashboardGuard, labGuard } from './core/guards';
import { AccessRefused } from './features/access/access-refused';
import { Forbidden } from './features/access/forbidden';
import { NotFound } from './features/access/not-found';
import { SignedOut } from './features/access/signed-out';
import { Home } from './features/home/home';
import { Placeholder } from './features/placeholder/placeholder';
import { Privacy } from './features/privacy/privacy';

export const routes: Routes = [
  // Public pages: they never start the login by themselves (contracts/api.md).
  { path: 'acesso-recusado', title: 'Acesso ao catálogo', component: AccessRefused },
  { path: 'saida', title: 'Você saiu', component: SignedOut },
  { path: 'privacidade', title: 'Privacidade', component: Privacy },

  { path: '', pathMatch: 'full', title: 'Catálogo', component: Home, canActivate: [authGuard] },
  {
    path: 'minhas-ideias',
    title: 'Minhas ideias',
    component: Placeholder,
    canActivate: [authGuard],
  },
  {
    path: 'painel',
    title: 'Painel da Gestão',
    component: Placeholder,
    canActivate: [authGuard, dashboardGuard],
  },
  {
    path: 'perfis',
    title: 'Perfis',
    component: Placeholder,
    canActivate: [authGuard, labGuard],
  },
  { path: 'sem-permissao', title: 'Página restrita', component: Forbidden },
  { path: '**', title: 'Página não encontrada', component: NotFound },
];

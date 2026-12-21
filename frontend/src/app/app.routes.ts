import { Routes } from '@angular/router';

import { authGuard, dashboardGuard, labGuard } from './core/guards';
import { AccessRefused } from './features/access/access-refused';
import { Forbidden } from './features/access/forbidden';
import { NotFound } from './features/access/not-found';
import { SignOut } from './features/access/sign-out';
import { Catalog } from './features/catalog/catalog';
import { Dashboard } from './features/dashboard/dashboard';
import { Home } from './features/home/home';
import { IdeaEditor } from './features/idea-editor/idea-editor';
import { IdeaPage } from './features/idea/idea';
import { MyIdeas } from './features/my-ideas/my-ideas';
import { Privacy } from './features/privacy/privacy';
import { Roles } from './features/roles/roles';

export const routes: Routes = [
  // Public pages: they never start the login by themselves (contracts/api.md).
  { path: '', pathMatch: 'full', title: 'Início', component: Home },
  { path: 'acesso-recusado', title: 'Acesso ao catálogo', component: AccessRefused },
  { path: 'sair', title: 'Sair', component: SignOut },
  { path: 'privacidade', title: 'Privacidade', component: Privacy },

  { path: 'ideias', title: 'Catálogo', component: Catalog, canActivate: [authGuard] },
  {
    path: 'minhas-ideias',
    title: 'Minhas ideias',
    component: MyIdeas,
    canActivate: [authGuard],
  },
  {
    path: 'ideias/nova',
    title: 'Cadastrar ideia',
    component: IdeaEditor,
    canActivate: [authGuard],
  },
  { path: 'ideias/:id', title: 'Ideia', component: IdeaPage, canActivate: [authGuard] },
  {
    path: 'ideias/:id/editar',
    title: 'Editar rascunho',
    component: IdeaEditor,
    canActivate: [authGuard],
  },
  {
    path: 'painel',
    title: 'Painel da Gestão',
    component: Dashboard,
    canActivate: [authGuard, dashboardGuard],
  },
  {
    path: 'perfis',
    title: 'Perfis',
    component: Roles,
    canActivate: [authGuard, labGuard],
  },
  { path: 'sem-permissao', title: 'Página restrita', component: Forbidden },
  { path: '**', title: 'Página não encontrada', component: NotFound },
];

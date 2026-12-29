import { HttpTestingController } from '@angular/common/http/testing';
import { Component } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { Router, provideRouter } from '@angular/router';
import { RouterTestingHarness } from '@angular/router/testing';

import { buttonNamed, nextRequest, settle, textOf } from '../../../testing/ideas';
import { httpProviders, person } from '../../../testing/session';
import { Announcer } from '../../core/announcer';
import { Person } from '../../core/api.types';
import { SessionService } from '../../core/session';
import { Roles } from './roles';

@Component({ template: 'catálogo' })
class CatalogStub {}

const ME = person({ id: 'me', name: 'Eu Mesma', is_lab: true });
const LAB_TWO = person({ id: 'l2', name: 'Lia Dois', email: 'lia@tre-pi.example', is_lab: true });
const RETIRED = person({ id: 'l3', name: 'Rui Três', is_lab: true, is_active: false });
const MANAGER = person({ id: 'g1', name: 'Gil Gestor', is_management: true });

describe('Roles', () => {
  let page: HTMLElement;
  let harness: RouterTestingHarness;

  async function open(lab: Person[] = [ME, LAB_TWO, RETIRED], management: Person[] = [MANAGER]) {
    TestBed.configureTestingModule({
      providers: [
        ...httpProviders,
        provideRouter([
          { path: 'perfis', component: Roles },
          { path: 'ideias', component: CatalogStub },
        ]),
      ],
    });
    TestBed.inject(SessionService).me.set(ME);
    harness = await RouterTestingHarness.create('/perfis');
    page = harness.routeNativeElement!;
    document.body.appendChild(harness.fixture.nativeElement);
    await answerMembers(lab, management);
  }

  async function answerMembers(lab: Person[], management: Person[]) {
    (await nextRequest('GET', '/roles/lab')).flush(lab);
    (await nextRequest('GET', '/roles/management')).flush(management);
    await settle(harness.fixture);
  }

  afterEach(() => harness?.fixture.nativeElement.remove());

  const section = (name: string) =>
    [...page.querySelectorAll<HTMLElement>('section')].find((item) =>
      textOf(item.querySelector('h2')!).includes(name),
    )!;
  const dialog = () => page.querySelector<HTMLElement>('[role=dialog]');

  async function search(text: string, found: Person[], count = found.length) {
    const field = page.querySelector<HTMLInputElement>('input[type=search]')!;
    field.value = text;
    field.dispatchEvent(new Event('input'));
    buttonNamed(page, 'Buscar').click();
    (await nextRequest('GET', `/users?q=${text}&limit=20`)).flush({
      items: found,
      count,
    });
    await settle(harness.fixture);
  }

  it('lists the members of each role and marks the deactivated ones (FR-004)', async () => {
    await open();
    const lab = textOf(section('Laboratório'));
    expect(lab).toContain('Eu Mesma');
    expect(lab).toContain('Lia Dois');
    expect(lab).toMatch(/Rui Três.*Desativado/);
    expect(lab).not.toMatch(/Lia Dois[^R]*Desativado/);
    expect(textOf(section('Gestão'))).toContain('Gil Gestor');
    expect(buttonNamed(section('Laboratório'), 'Remover Rui Três')).toBeTruthy();
  });

  it('says that only people who have signed in once can be found (research R2)', async () => {
    await open();
    const field = page.querySelector<HTMLInputElement>('input[type=search]')!;
    const help = page.querySelector(`#${field.getAttribute('aria-describedby')}`)!;
    expect(textOf(help as HTMLElement)).toBe(
      'Só aparecem pessoas que já entraram no Castanha ao menos uma vez e que não estão ' +
        'desativadas. Se alguém não aparecer, peça que entre primeiro.',
    );
  });

  it('finds people and offers only the roles they do not have', async () => {
    await open();
    const maria = person({ id: 'u5', name: 'Maria Cinco', email: 'maria@tre-pi.example' });
    await search('maria', [maria, MANAGER]);
    const results = page.querySelector<HTMLElement>('[data-results]')!;
    expect(textOf(results)).toContain('maria@tre-pi.example');
    expect(buttonNamed(results, 'Incluir Maria Cinco no Laboratório')).toBeTruthy();
    expect(buttonNamed(results, 'Conceder Gestão a Maria Cinco')).toBeTruthy();
    expect(() => buttonNamed(results, 'Conceder Gestão a Gil Gestor')).toThrow();
  });

  it('says which roles each person found already has (D-55)', async () => {
    await open();
    await search('l', [LAB_TWO, MANAGER]);
    const [lia, gil] = page.querySelectorAll<HTMLElement>('[data-results] li');
    expect(textOf(lia)).toContain('Já é do Laboratório');
    expect(textOf(lia)).not.toContain('Já tem o perfil Gestão');
    expect(buttonNamed(lia, 'Conceder Gestão a Lia Dois')).toBeTruthy();
    expect(textOf(gil)).toContain('Já tem o perfil Gestão');
    expect(textOf(gil)).not.toContain('Já é do Laboratório');
    expect(buttonNamed(gil, 'Incluir Gil Gestor no Laboratório')).toBeTruthy();
  });

  it('starts with "Incluir pessoas" and explains each role beside its members (D-54)', async () => {
    await open();
    const titles = [...page.querySelectorAll<HTMLElement>('h2')].map(textOf);
    expect(titles).toEqual(['Incluir pessoas', 'Laboratório de Inovação', 'Gestão']);
    expect(textOf(section('Laboratório'))).toContain(
      'Faz a curadoria e a moderação e administra estes perfis.',
    );
    expect(textOf(section('Gestão'))).toContain(
      'Acessa o Painel da Gestão e pode priorizar ideias.',
    );
    expect(textOf(page)).toContain('Cada concessão e remoção fica registrada.');
  });

  it('lists everyone when the search is empty (D-55)', async () => {
    await open();
    await search('', [ME, LAB_TWO, MANAGER]);
    expect(page.querySelectorAll('[data-results] li')).toHaveLength(3);
  });

  it('says how many people were found when they do not all fit (D-86)', async () => {
    await open();
    await search('l', [LAB_TWO, MANAGER], 1202);
    const results = page.querySelector<HTMLElement>('[data-results]')!;
    expect(textOf(results)).toContain(
      'Mostrando 2 de 1.202. Refine a busca para encontrar outras pessoas.',
    );
    await search('lia', [LAB_TWO]);
    expect(textOf(results)).not.toContain('Mostrando');
  });

  it('says so when a role has no members', async () => {
    await open([ME], []);
    expect(textOf(section('Gestão'))).toContain('Ninguém tem este perfil.');
  });

  it('says so when nobody is found', async () => {
    await open();
    await search('zzz', []);
    expect(textOf(page)).toContain('Ninguém encontrado');
  });

  it('grants a role after the confirmation and shows the new member', async () => {
    await open();
    const maria = person({ id: 'u5', name: 'Maria Cinco' });
    await search('maria', [maria]);
    buttonNamed(page, 'Conceder Gestão a Maria Cinco').click();
    await settle(harness.fixture);
    expect(textOf(dialog()!)).toMatch(/Maria Cinco.*Painel da Gestão/);
    buttonNamed(dialog()!, 'Cancelar').click();
    await settle(harness.fixture);
    TestBed.inject(HttpTestingController).verify();

    buttonNamed(page, 'Conceder Gestão a Maria Cinco').click();
    await settle(harness.fixture);
    buttonNamed(dialog()!, 'Confirmar').click();
    const request = await nextRequest('POST', '/roles/management');
    expect(request.request.body).toEqual({ user_id: 'u5' });
    request.flush({ ...maria, is_management: true });
    await answerMembers([ME, LAB_TWO], [MANAGER, { ...maria, is_management: true }]);
    expect(dialog()).toBeNull();
    expect(textOf(section('Gestão'))).toContain('Maria Cinco');
    expect(TestBed.inject(Announcer).message()).toContain('Maria Cinco');
    // The button is gone.
    expect(document.activeElement).toBe(section('Incluir pessoas').querySelector('h2'));
  });

  it('removes a member after the confirmation', async () => {
    await open();
    buttonNamed(section('Gestão'), 'Remover Gil Gestor').click();
    await settle(harness.fixture);
    buttonNamed(dialog()!, 'Confirmar').click();
    (await nextRequest('DELETE', '/roles/management/g1')).flush(null, {
      status: 204,
      statusText: 'No Content',
    });
    await answerMembers([ME, LAB_TWO], []);
    expect(textOf(section('Gestão'))).not.toContain('Gil Gestor');
    expect(document.activeElement).toBe(section('Gestão').querySelector('h2'));
  });

  it('shows why the last active member cannot leave (FR-005)', async () => {
    await open([ME, RETIRED]);
    buttonNamed(section('Laboratório'), 'Remover Eu Mesma').click();
    await settle(harness.fixture);
    expect(textOf(dialog()!)).toMatch(/perderá as funções de curadoria/);
    buttonNamed(dialog()!, 'Confirmar').click();
    (await nextRequest('DELETE', '/roles/lab/me')).flush(
      { code: 'last_lab_member', message: 'O Laboratório precisa de pelo menos um membro ativo.' },
      { status: 409, statusText: 'Conflict' },
    );
    await settle(harness.fixture);
    expect(textOf(dialog()!)).toContain('pelo menos um membro ativo');
  });

  it('leaves the page after removing oneself from the Laboratório', async () => {
    await open();
    buttonNamed(section('Laboratório'), 'Remover Eu Mesma').click();
    await settle(harness.fixture);
    buttonNamed(dialog()!, 'Confirmar').click();
    (await nextRequest('DELETE', '/roles/lab/me')).flush(null, {
      status: 204,
      statusText: 'No Content',
    });
    (await nextRequest('GET', '/me')).flush({ ...ME, is_lab: false });
    await vi.waitFor(() => expect(TestBed.inject(Router).url).toBe('/ideias'));
    expect(TestBed.inject(SessionService).me()!.is_lab).toBe(false);
  });
});

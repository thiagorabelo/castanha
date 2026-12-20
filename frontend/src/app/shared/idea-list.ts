import { Component, OnInit, input, signal } from '@angular/core';
import { RouterLink } from '@angular/router';

import { IdeaSummary, Paged } from '../core/api.types';
import { STATUS_LABELS, formatDate } from '../core/format';
import { errorMessage } from '../core/ideas-api';

/** Simple list of the catalog and of "Minhas ideias". */
@Component({
  selector: 'app-idea-list',
  imports: [RouterLink],
  template: `
    @if (error()) {
      <p role="alert" class="error">{{ error() }}</p>
    } @else if (!page()) {
      <p>Carregando…</p>
    } @else if (!page()!.count) {
      <p>{{ empty() }}</p>
    } @else {
      @if (page()!.count > page()!.items.length) {
        <p>Mostrando as {{ page()!.items.length }} mais recentes, de {{ page()!.count }}.</p>
      }
      <ul class="!list-none !space-y-0 divide-y divide-gray-300 !pl-0">
        @for (idea of page()!.items; track idea.id) {
          <li class="py-3">
            <a class="text-lg font-bold" [routerLink]="['/ideias', idea.id]">{{ idea.title }}</a>
            <p class="!my-0 text-gray-700">
              {{ labels[idea.status] }}
              @if (idea.published_at) {
                · Publicada em {{ date(idea.published_at) }}
              }
              @if (idea.author) {
                · Autor: {{ idea.author.name }}
              }
              @if (idea.is_hidden) {
                · <strong>Ocultada pela moderação</strong>
              }
            </p>
          </li>
        }
      </ul>
    }
  `,
})
export class IdeaList implements OnInit {
  readonly load = input.required<() => Promise<Paged<IdeaSummary>>>();
  readonly empty = input.required<string>();

  protected readonly page = signal<Paged<IdeaSummary> | null>(null);
  protected readonly error = signal('');
  protected readonly labels = STATUS_LABELS;
  protected readonly date = formatDate;

  async ngOnInit(): Promise<void> {
    try {
      this.page.set(await this.load()());
    } catch (error) {
      this.error.set(errorMessage(error));
    }
  }
}

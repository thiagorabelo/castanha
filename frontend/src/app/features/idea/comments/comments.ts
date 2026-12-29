import { NgTemplateOutlet } from '@angular/common';
import { HttpErrorResponse } from '@angular/common/http';
import {
  Component,
  Injector,
  OnInit,
  computed,
  inject,
  input,
  output,
  signal,
  afterNextRender,
} from '@angular/core';

import { Announcer } from '../../../core/announcer';
import { IdeaComment, IdeaDetail } from '../../../core/api.types';
import { CurationApi } from '../../../core/curation-api';
import { formatDate } from '../../../core/format';
import { IdeasApi, errorMessage } from '../../../core/ideas-api';
import { SessionService } from '../../../core/session';
import { ConfirmDialog } from '../../../shared/confirm-dialog/confirm-dialog';

const MAX_LENGTH = 5000;
const HIDDEN = 'um comentário ocultado';

/** A comment ready to be drawn: whom it answers, when it is deeper than the indented levels. */
interface Row {
  comment: IdeaComment;
  replyTo: string | null;
  children: Row[];
}

function label(comment: IdeaComment): string {
  return comment.author?.name ?? HIDDEN;
}

/**
 * Replies are indented in two levels. Anything deeper stays at the second level, in order, and says
 * whom it answers (data-model.md, "Comment").
 */
export function layout(roots: IdeaComment[]): Row[] {
  const flatten = (parent: IdeaComment, shallow: boolean): Row[] =>
    parent.replies.flatMap((reply) => [
      { comment: reply, replyTo: shallow ? null : label(parent), children: [] },
      ...flatten(reply, false),
    ]);
  return roots.map((root) => ({
    comment: root,
    replyTo: null,
    children: root.replies.map((reply) => ({
      comment: reply,
      replyTo: null,
      children: flatten(reply, true),
    })),
  }));
}

/** The discussion of an idea (FR-040 to FR-045, FR-063) and its moderation (FR-074, FR-075). */
@Component({
  selector: 'app-comments',
  imports: [ConfirmDialog, NgTemplateOutlet],
  host: { class: 'block' },
  template: `
    <h2 class="mt-0">Discussão</h2>

    @if (!idea().discussion_open) {
      <p role="status" class="notice">
        A discussão está encerrada: os comentários continuam visíveis, mas não aceitam novos
        comentários nem respostas.
      </p>
    } @else if (!canComment()) {
      <p role="status" class="notice">
        Esta ideia foi ocultada pela moderação. Só o Laboratório de Inovação pode comentar nela.
      </p>
    }

    @if (loaded(); as tree) {
      @if (tree.length) {
        <ul role="list" class="list-none space-y-0 pl-0">
          @for (row of rows(); track row.comment.id) {
            <ng-container *ngTemplateOutlet="node; context: { $implicit: row }" />
          }
        </ul>
      } @else if (!loadFailed()) {
        <p>Ainda não há comentários.</p>
      }
    }
    @if (loadFailed()) {
      <p class="error">
        Não foi possível carregar os comentários agora. Tente de novo em instantes.
      </p>
    }

    @if (canComment()) {
      <form class="mt-6 space-y-2" novalidate (submit)="send($event, null)">
        <label for="novo-comentario" class="font-bold">Seu comentário</label>
        @if (reminder()) {
          <ng-container *ngTemplateOutlet="remind; context: { id: 'lembrete-autoria' }" />
        }
        <textarea
          id="novo-comentario"
          class="field"
          rows="4"
          [maxLength]="max"
          [attr.aria-describedby]="reminder() ? 'lembrete-autoria' : null"
          [value]="text()"
          (input)="text.set($any($event.target).value)"
        ></textarea>
        @if (errorAt() === 'root') {
          <p role="alert" class="error">{{ error() }}</p>
        }
        <p>
          <button type="submit" class="button" [attr.aria-disabled]="busy()">Comentar</button>
        </p>
      </form>
    } @else if (unsent()) {
      <p role="alert" class="error">{{ error() }}</p>
      <label for="texto-nao-enviado" class="font-bold">Seu texto não foi enviado:</label>
      <textarea
        id="texto-nao-enviado"
        class="field"
        rows="4"
        readonly
        [value]="unsent()"
      ></textarea>
    }

    <ng-template #remind let-id="id">
      <p [id]="id" class="notice">
        Não divulgue quem é o autor da ideia, nem por indícios: ele ainda não foi revelado aos
        demais servidores.
      </p>
    </ng-template>

    <ng-template #node let-row>
      <li class="border-t border-track py-4 wrap-anywhere" [attr.data-comment]="row.comment.id">
        @if (row.comment.hidden) {
          <p class="notice">Comentário ocultado pela moderação.</p>
        }
        @if (row.comment.text !== null) {
          <p class="my-0 font-bold">
            {{ row.comment.author?.name }}
            <time
              class="text-sm font-normal text-ink-soft"
              [attr.datetime]="row.comment.created_at"
            >
              · {{ date(row.comment.created_at) }}
            </time>
          </p>
          @if (row.replyTo) {
            <p class="my-0 text-sm text-ink-soft">em resposta a {{ row.replyTo }}</p>
          }
          <p class="my-1 whitespace-pre-wrap">{{ row.comment.text }}</p>
        } @else if (row.replyTo) {
          <p class="my-0 text-sm text-ink-soft">em resposta a {{ row.replyTo }}</p>
        }

        @if ((canComment() && replyingTo() !== row.comment.id) || isLab()) {
          <p class="my-1 flex flex-wrap gap-x-5 gap-y-1">
            @if (canComment() && replyingTo() !== row.comment.id) {
              <button type="button" class="link" (click)="reply(row.comment)">
                Responder<span class="sr-only"> a {{ nameOf(row.comment) }}</span>
              </button>
            }
            @if (isLab()) {
              <button
                type="button"
                class="link"
                [attr.data-moderate]="row.comment.id"
                (click)="moderate(row.comment)"
              >
                {{ row.comment.hidden ? 'Restaurar comentário' : 'Ocultar comentário'
                }}<span class="sr-only"> de {{ nameOf(row.comment) }}</span>
              </button>
            }
          </p>
        }

        @if (canComment() && replyingTo() === row.comment.id) {
          <form class="space-y-2" novalidate (submit)="send($event, row.comment.id)">
            <label [for]="'resposta-' + row.comment.id" class="font-bold">
              Sua resposta a {{ nameOf(row.comment) }}
            </label>
            @if (reminder()) {
              <ng-container
                *ngTemplateOutlet="remind; context: { id: 'lembrete-autoria-' + row.comment.id }"
              />
            }
            <textarea
              [id]="'resposta-' + row.comment.id"
              class="field"
              rows="3"
              [maxLength]="max"
              [attr.aria-describedby]="reminder() ? 'lembrete-autoria-' + row.comment.id : null"
              [value]="text()"
              (input)="text.set($any($event.target).value)"
            ></textarea>
            @if (errorAt() === row.comment.id) {
              <p role="alert" class="error">{{ error() }}</p>
            }
            <p class="flex flex-wrap gap-3">
              <button type="submit" class="button" [attr.aria-disabled]="busy()">
                Enviar resposta
              </button>
              <button type="button" class="button-secondary" (click)="cancelReply()">
                Cancelar
              </button>
            </p>
          </form>
        }

        @if (row.children.length) {
          <ul
            role="list"
            class="mt-2 mb-0 list-none space-y-0 border-l-3 border-track pl-4.5 [&>li:first-child]:border-t-0 [&>li:first-child]:pt-1"
          >
            @for (child of row.children; track child.comment.id) {
              <ng-container *ngTemplateOutlet="node; context: { $implicit: child }" />
            }
          </ul>
        }
      </li>
    </ng-template>

    @if (moderating(); as target) {
      <app-confirm-dialog
        [heading]="target.hidden ? 'Restaurar o comentário?' : 'Ocultar o comentário?'"
        [message]="
          target.hidden
            ? 'O comentário voltará a ser exibido a todos.'
            : 'O comentário deixará de ser exibido aos demais servidores; as respostas continuam visíveis. Nada é apagado. O autor do comentário receberá um e-mail com a justificativa.'
        "
        [confirmLabel]="target.hidden ? 'Restaurar' : 'Ocultar'"
        [justification]="target.hidden ? 'optional' : 'required'"
        [reminder]="reminder()"
        [busy]="busy()"
        [error]="moderationError()"
        (confirmed)="applyModeration(target, $event)"
        (cancelled)="moderating.set(null)"
      />
    }
  `,
})
export class Comments implements OnInit {
  private readonly api = inject(IdeasApi);
  private readonly curation = inject(CurationApi);
  private readonly announcer = inject(Announcer);
  private readonly session = inject(SessionService);
  private readonly injector = inject(Injector);

  readonly idea = input.required<IdeaDetail>();
  /** The idea as the server has it now, after it refused a comment. */
  readonly refreshed = output<IdeaDetail>();

  protected readonly max = MAX_LENGTH;
  protected readonly date = formatDate;
  protected readonly loaded = signal<IdeaComment[] | null>(null);
  protected readonly loadFailed = signal(false);
  protected readonly text = signal('');
  protected readonly replyingTo = signal<string | null>(null);
  protected readonly busy = signal(false);
  protected readonly error = signal('');
  /** Where the message goes: "root" for the main form, or the id of the comment being answered. */
  protected readonly errorAt = signal<string | null>(null);
  /** The text the server refused, kept on the screen when its form is gone. */
  protected readonly unsent = signal('');
  /** The comment whose hiding or restoring waits for confirmation. */
  protected readonly moderating = signal<IdeaComment | null>(null);
  protected readonly moderationError = signal('');

  protected readonly isLab = computed(() => !!this.session.me()?.is_lab);

  protected readonly rows = computed(() => layout(this.loaded() ?? []));
  /** The server decides; this only avoids a form that would be refused (FR-045). */
  protected readonly canComment = computed(
    () => this.idea().discussion_open && (!this.idea().is_hidden || !!this.session.me()?.is_lab),
  );
  /** FR-063: only for the Laboratório, and only while the author is not revealed. */
  protected readonly reminder = computed(
    () => !!this.session.me()?.is_lab && this.idea().status === 'IN_REVIEW',
  );

  ngOnInit(): Promise<void> {
    return this.load();
  }

  protected nameOf(comment: IdeaComment): string {
    return label(comment);
  }

  protected reply(comment: IdeaComment): void {
    this.replyingTo.set(comment.id);
    this.text.set('');
    this.clearError();
    afterNextRender(() => document.getElementById(`resposta-${comment.id}`)?.focus(), {
      injector: this.injector,
    });
  }

  protected moderate(comment: IdeaComment): void {
    this.moderationError.set('');
    this.moderating.set(comment);
  }

  /** Hides or restores, then shows the discussion again with the focus on the same comment. */
  protected async applyModeration(comment: IdeaComment, justification: string | null) {
    if (this.busy()) {
      return;
    }
    this.busy.set(true);
    this.moderationError.set('');
    try {
      if (comment.hidden) {
        await this.curation.restoreComment(comment.id, justification);
      } else {
        await this.curation.hideComment(comment.id, justification ?? '');
      }
      this.moderating.set(null);
      this.announcer.announce(comment.hidden ? 'Comentário restaurado.' : 'Comentário ocultado.');
      await this.load();
      afterNextRender(
        () => document.querySelector<HTMLElement>(`button[data-moderate="${comment.id}"]`)?.focus(),
        { injector: this.injector },
      );
    } catch (error) {
      this.moderationError.set(errorMessage(error));
    } finally {
      this.busy.set(false);
    }
  }

  protected cancelReply(): void {
    this.replyingTo.set(null);
    this.text.set('');
    this.clearError();
  }

  protected async send(event: Event, parentId: string | null): Promise<void> {
    event.preventDefault();
    if (this.busy()) {
      return;
    }
    const text = this.text().trim();
    const at = parentId ?? 'root';
    if (!text) {
      this.fail(at, 'Escreva o comentário antes de enviar.');
      return;
    }
    this.busy.set(true);
    this.clearError();
    try {
      await this.api.comment(this.idea().id, text, parentId);
      this.text.set('');
      this.replyingTo.set(null);
      this.announcer.announce('Comentário publicado.');
      await this.load();
    } catch (error) {
      this.fail(at, errorMessage(error));
      if (error instanceof HttpErrorResponse && error.status === 409) {
        this.unsent.set(text);
        await this.refresh();
      }
    } finally {
      this.busy.set(false);
    }
  }

  private fail(at: string, message: string): void {
    this.error.set(message);
    this.errorAt.set(at);
    this.announcer.announce(message);
  }

  private clearError(): void {
    this.error.set('');
    this.errorAt.set(null);
    this.unsent.set('');
  }

  private async refresh(): Promise<void> {
    try {
      this.refreshed.emit(await this.api.get(this.idea().id));
    } catch {
      // The message above is already on the screen.
    }
  }

  private async load(): Promise<void> {
    try {
      this.loaded.set(await this.api.comments(this.idea().id));
      this.loadFailed.set(false);
    } catch {
      this.loadFailed.set(true);
    }
  }
}

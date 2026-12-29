import { Location } from '@angular/common';
import { Component, ElementRef, OnInit, computed, inject, input, signal } from '@angular/core';
import { Router, RouterLink } from '@angular/router';

import { Attachment, AttachmentCreated, IdeaDetail } from '../../core/api.types';
import { formatNumber, formatSize } from '../../core/format';
import { IdeasApi, errorMessage, isNotFound } from '../../core/ideas-api';
import { EVALUATION_CANCELLED, Notices } from '../../core/notices';
import { AiProviderNotice } from '../../shared/ai-provider-notice';
import { ConfirmDialog } from '../../shared/confirm-dialog/confirm-dialog';
import { FileUpload } from '../../shared/file-upload';
import { Crumb, PageBand } from '../../shared/page-band/page-band';
import { PrivacyNotice } from '../../shared/privacy-notice';

const TITLE_MAX_LENGTH = 150;
const DESCRIPTION_MAX_LENGTH = 10_000;

interface IdeaText {
  title: string;
  description: string;
}

/**
 * Registers and edits a draft (FR-010, FR-015). Saving goes through three steps, in this order:
 * text, files and, if wanted, the request to the AI, which then already considers the files. What
 * was saved stays saved when a later step fails. "Cancelar" asks only when there is something to
 * lose (D-59).
 */
@Component({
  selector: 'app-idea-editor',
  imports: [AiProviderNotice, ConfirmDialog, FileUpload, PageBand, PrivacyNotice, RouterLink],
  templateUrl: './idea-editor.html',
})
export class IdeaEditor implements OnInit {
  private readonly api = inject(IdeasApi);
  private readonly router = inject(Router);
  private readonly location = inject(Location);
  private readonly nextPage = inject(Notices);
  private readonly element = inject<ElementRef<HTMLElement>>(ElementRef);

  /** From the address; absent when registering. */
  readonly id = input<string>();

  protected readonly heading = computed(() => (this.id() ? 'Editar rascunho' : 'Cadastrar ideia'));
  protected readonly path: Crumb[] = [{ label: 'Minhas ideias', url: '/minhas-ideias' }];

  protected readonly idea = signal<IdeaDetail | null>(null);
  protected readonly attachments = signal<Attachment[]>([]);
  protected readonly title = signal('');
  protected readonly description = signal('');
  protected readonly files = signal<File[]>([]);
  protected readonly askAi = signal(true);
  protected readonly titleMax = TITLE_MAX_LENGTH;
  protected readonly descriptionMax = DESCRIPTION_MAX_LENGTH;

  /** The text as the server has it; empty while there is no draft. */
  private readonly saved = signal<IdeaText>({ title: '', description: '' });
  /** The box of the AI does not count: it is not something written. */
  private readonly unsaved = computed(
    () =>
      this.title().trim() !== this.saved().title.trim() ||
      this.description().trim() !== this.saved().description.trim() ||
      this.files().length > 0,
  );
  /** Whether "Cancelar" is asking. */
  protected readonly discarding = signal(false);

  protected readonly loadError = signal('');
  protected readonly invalid = signal(false);
  protected readonly titleMissing = computed(() => this.invalid() && !this.title().trim());
  protected readonly descriptionMissing = computed(
    () => this.invalid() && !this.description().trim(),
  );
  /** What is being done now; empty when idle. */
  protected readonly step = signal('');
  protected readonly error = signal('');
  protected readonly notices = signal<string[]>([]);
  protected readonly size = formatSize;
  protected readonly number = formatNumber;
  private evaluationCancelled = false;

  async ngOnInit(): Promise<void> {
    const id = this.id();
    if (!id) {
      return;
    }
    try {
      const idea = await this.api.get(id);
      this.title.set(idea.title);
      this.description.set(idea.description);
      this.saved.set({ title: idea.title, description: idea.description });
      this.attachments.set(idea.attachments);
      this.idea.set(idea);
    } catch (error) {
      this.loadError.set(isNotFound(error) ? 'Não encontramos esta ideia.' : errorMessage(error));
    }
  }

  protected async detach(attachment: Attachment): Promise<void> {
    const idea = this.idea();
    if (!idea || this.step()) {
      return;
    }
    this.step.set(`Excluindo ${attachment.name}…`);
    this.error.set('');
    try {
      this.noteCancellation(await this.api.detach(idea.id, attachment.id));
      this.attachments.update((all) => all.filter((other) => other.id !== attachment.id));
      if (this.evaluationCancelled) {
        this.notices.set([EVALUATION_CANCELLED]);
      }
    } catch (error) {
      this.error.set(`${attachment.name} não foi excluído. ${errorMessage(error)}`);
    } finally {
      this.step.set('');
    }
  }

  protected cancel(): void {
    if (this.step()) {
      return;
    }
    if (this.unsaved()) {
      this.discarding.set(true);
    } else {
      this.leave();
    }
  }

  protected leave(): void {
    void this.router.navigateByUrl('/minhas-ideias');
  }

  protected async save(event: Event): Promise<void> {
    event.preventDefault();
    if (this.step()) {
      return;
    }
    const text = { title: this.title().trim(), description: this.description().trim() };
    this.invalid.set(!text.title || !text.description);
    if (this.invalid()) {
      const field = text.title ? '#descricao' : '#titulo';
      this.element.nativeElement.querySelector<HTMLElement>(field)?.focus();
      return;
    }
    this.error.set('');
    this.notices.set([]);
    try {
      await this.saveAll(text);
    } finally {
      this.step.set('');
    }
  }

  private async saveAll(text: IdeaText): Promise<void> {
    this.step.set('Salvando o rascunho…');
    let id: string;
    try {
      id = await this.saveText(text);
      this.saved.set(text);
    } catch (error) {
      this.error.set(`A ideia não foi salva. ${errorMessage(error)}`);
      return;
    }

    const notices: string[] = [];
    for (const file of this.files()) {
      this.step.set(`Enviando ${file.name}…`);
      try {
        const created = await this.api.attach(id, file);
        this.noteCancellation(created);
        this.attachments.update((all) => [...all, created]);
        this.files.update((files) => files.filter((other) => other !== file));
        notices.push(...warningsOf(created));
      } catch (error) {
        this.error.set(
          `O rascunho foi salvo, mas ${file.name} não foi anexado. ${errorMessage(error)}`,
        );
        this.notices.set([...notices, ...(this.evaluationCancelled ? [EVALUATION_CANCELLED] : [])]);
        return;
      }
    }

    let asked = false;
    if (this.askAi()) {
      this.step.set('Pedindo a avaliação da IA…');
      try {
        await this.api.requestEvaluation(id);
        asked = true;
      } catch (error) {
        notices.push(
          `O rascunho foi salvo, mas o pedido à IA não foi feito. ${errorMessage(error)}`,
        );
      }
    }
    if (this.evaluationCancelled && !asked) {
      notices.push(EVALUATION_CANCELLED);
    }
    this.nextPage.set(notices);
    await this.router.navigate(['/ideias', id]);
  }

  private async saveText(text: IdeaText): Promise<string> {
    const current = this.idea();
    if (current) {
      this.noteCancellation(await this.api.update(current.id, text));
      return current.id;
    }
    const created = await this.api.create(text);
    this.idea.set(created);
    // Reloading the page from now on opens this draft instead of registering another one.
    this.location.replaceState(`/ideias/${created.id}/editar`);
    return created.id;
  }

  private noteCancellation(answer: { evaluation_cancelled: boolean }): void {
    this.evaluationCancelled ||= answer.evaluation_cancelled;
  }
}

function warningsOf(created: AttachmentCreated): string[] {
  return created.warnings.map((warning) =>
    warning === 'SIGNATURE_REMOVED'
      ? `A assinatura digital de ${created.name} foi removida, porque identifica quem assinou.`
      : `Os metadados do vídeo ${created.name} foram mantidos e podem identificar você.`,
  );
}

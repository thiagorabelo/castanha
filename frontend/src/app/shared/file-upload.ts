import { Component, computed, inject, input, model, signal } from '@angular/core';

import { formatSize } from '../core/format';
import { SessionService } from '../core/session';

const EXTENSIONS = '.pdf,.jpg,.jpeg,.png,.webp,.mp4,.webm,.mov';

/** The browser may not know the type of a video; the server always checks the content. */
function isVideo(file: File): boolean {
  return file.type.startsWith('video/') || /\.(mp4|webm|mov)$/i.test(file.name);
}

/** Chooses files to be sent later. The limits are shown beforehand and checked here (FR-013). */
@Component({
  selector: 'app-file-upload',
  host: { class: 'block' },
  template: `
    <label for="arquivos" class="mb-1.5 block text-lg font-bold"
      >Anexos <span class="font-normal">(opcional)</span></label
    >
    <!-- The dashes are only a drawing: the field is the only thing to use here. -->
    <div class="rounded-card border-2 border-dashed border-line px-5 py-4.5 max-md:px-4">
      <!-- The text of the browser is hidden: the list below says which files were chosen. -->
      <input
        #field
        id="arquivos"
        type="file"
        multiple
        class="block min-h-11 w-full cursor-pointer rounded-full text-transparent file:min-h-11 file:cursor-pointer file:rounded-full file:border-2 file:border-solid file:border-brand file:bg-white file:px-5 file:py-2 file:font-bold file:text-brand hover:file:bg-surface-hover"
        [accept]="extensions"
        [attr.aria-describedby]="describedBy() + ' arquivos-limites'"
        (change)="add(field)"
      />
      <p id="arquivos-limites" class="mt-3 mb-0 text-[0.9375rem] text-ink-soft">
        PDF, imagem (JPEG, PNG ou WebP) ou vídeo (MP4, WebM ou MOV).
        @if (config(); as config) {
          Até {{ config.max_attachments }} anexos, com até
          {{ size(config.max_image_pdf_bytes) }} por PDF ou imagem e até
          {{ size(config.max_video_bytes) }} por vídeo.
        }
      </p>
    </div>
    @if (refusals().length) {
      <div role="alert" class="error wrap-anywhere">
        @for (refusal of refusals(); track $index) {
          <p>{{ refusal }}</p>
        }
      </div>
    }
    @if (files().length) {
      <ul role="list" aria-label="Arquivos a enviar" class="mb-0 list-none space-y-0 pl-0">
        @for (file of files(); track file) {
          <li class="flex items-center justify-between gap-4 border-b border-track py-1">
            <span class="min-w-0 wrap-anywhere"
              >{{ file.name }}
              <span class="text-sm text-ink-soft">{{ size(file.size) }}</span></span
            >
            <button type="button" class="link min-h-11 shrink-0" (click)="remove(file)">
              Retirar<span class="sr-only"> {{ file.name }}</span>
            </button>
          </li>
        }
      </ul>
    }
    @if (hasVideo()) {
      <p role="status" class="notice">
        Os metadados do vídeo são mantidos e podem identificar você, como o local da gravação e o
        nome do aparelho. Confira o arquivo antes de salvar.
      </p>
    }
  `,
})
export class FileUpload {
  protected readonly config = inject(SessionService).config;
  protected readonly extensions = EXTENSIONS;
  protected readonly size = formatSize;

  readonly files = model<File[]>([]);
  /** Attachments the idea already has. */
  readonly existing = input(0);
  /** Ids of the notices about this field. */
  readonly describedBy = input('');

  protected readonly refusals = signal<string[]>([]);
  protected readonly hasVideo = computed(() => this.files().some(isVideo));

  protected add(field: HTMLInputElement): void {
    const config = this.config();
    const accepted = [...this.files()];
    const refusals: string[] = [];
    for (const file of Array.from(field.files ?? [])) {
      const limit = isVideo(file) ? config?.max_video_bytes : config?.max_image_pdf_bytes;
      if (limit !== undefined && file.size > limit) {
        refusals.push(`${file.name} é grande demais: o limite é ${formatSize(limit)}.`);
      } else if (config && this.existing() + accepted.length >= config.max_attachments) {
        refusals.push(
          `${file.name} não foi incluído: cada ideia pode ter até ${config.max_attachments} anexos.`,
        );
      } else {
        accepted.push(file);
      }
    }
    this.refusals.set(refusals);
    this.files.set(accepted);
    field.value = ''; // allows choosing the same file again
  }

  protected remove(file: File): void {
    this.refusals.set([]);
    this.files.update((files) => files.filter((other) => other !== file));
  }
}

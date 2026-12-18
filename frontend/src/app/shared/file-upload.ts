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
  template: `
    <label for="arquivos" class="font-bold">Anexos (opcional)</label>
    <p id="arquivos-limites" class="!my-1">
      PDF, imagem (JPEG, PNG ou WebP) ou vídeo (MP4, WebM ou MOV).
      @if (config(); as config) {
        Cada ideia pode ter até {{ config.max_attachments }} anexos, com até
        {{ size(config.max_image_pdf_bytes) }} por PDF ou imagem e até
        {{ size(config.max_video_bytes) }} por vídeo.
      }
    </p>
    <input
      #field
      id="arquivos"
      type="file"
      multiple
      class="field"
      [accept]="extensions"
      [attr.aria-describedby]="describedBy() + ' arquivos-limites'"
      (change)="add(field)"
    />
    @if (refusals().length) {
      <div role="alert" class="error">
        @for (refusal of refusals(); track $index) {
          <p>{{ refusal }}</p>
        }
      </div>
    }
    @if (hasVideo()) {
      <p role="status" class="border-l-4 border-amber-600 bg-amber-50 px-4 py-2">
        Os metadados do vídeo são mantidos e podem identificar você, como o local da gravação e o
        nome do aparelho. Confira o arquivo antes de salvar.
      </p>
    }
    @if (files().length) {
      <ul aria-label="Arquivos a enviar">
        @for (file of files(); track file) {
          <li>
            {{ file.name }} ({{ size(file.size) }})
            <button type="button" class="link" (click)="remove(file)">
              Retirar<span class="sr-only"> {{ file.name }}</span>
            </button>
          </li>
        }
      </ul>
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

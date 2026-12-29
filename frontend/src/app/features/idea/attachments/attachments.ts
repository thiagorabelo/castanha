import { NgTemplateOutlet } from '@angular/common';
import { Component, input, signal } from '@angular/core';

import { Attachment } from '../../../core/api.types';
import { formatSize } from '../../../core/format';
import { Modal } from '../../../shared/modal/modal';

/** The accepted types that have no picture of their own to show in the square. */
const TYPES: Record<string, string> = {
  'application/pdf': 'PDF',
  'video/mp4': 'MP4',
  'video/webm': 'WEBM',
  'video/quicktime': 'MOV',
};

/**
 * The attachments of an idea (FR-214, R208). Images and videos open in a dialog, from the same
 * address of the download. A PDF is only downloaded: never in an `iframe`, `embed` or new tab.
 */
@Component({
  selector: 'app-attachments',
  imports: [Modal, NgTemplateOutlet],
  host: { class: 'block' },
  template: `
    <h2 class="mt-0">Anexos</h2>
    <ul role="list" class="my-0 list-none space-y-0 pl-0">
      @for (attachment of attachments(); track attachment.id) {
        <li class="flex flex-wrap items-center gap-x-4 gap-y-3 border-t border-track py-3">
          @switch (attachment.kind) {
            @case ('IMAGE') {
              <button
                type="button"
                class="h-18 w-28 shrink-0 cursor-pointer rounded-field bg-badge"
                (click)="open(attachment)"
              >
                <img
                  class="size-full rounded-field object-cover"
                  loading="lazy"
                  alt=""
                  [src]="attachment.download_url"
                />
                <span class="sr-only">Abrir a imagem {{ attachment.name }}</span>
              </button>
            }
            @case ('VIDEO') {
              <button
                type="button"
                class="h-18 w-28 shrink-0 cursor-pointer rounded-field border-2 border-brand bg-badge font-extrabold text-brand hover:bg-surface-hover"
                (click)="open(attachment)"
              >
                <span aria-hidden="true">{{ type(attachment) }}</span>
                <span class="sr-only">Abrir o vídeo {{ attachment.name }}</span>
              </button>
            }
            @default {
              <span
                aria-hidden="true"
                class="grid h-18 w-28 shrink-0 place-items-center rounded-field bg-badge font-extrabold text-brand"
                >{{ type(attachment) }}</span
              >
            }
          }
          <div class="min-w-0 flex-[1_1_10rem]">
            <span class="block font-bold wrap-anywhere">{{ attachment.name }}</span>
            <span class="block text-sm text-ink-soft">{{ size(attachment.size_bytes) }}</span>
          </div>
          <ng-container *ngTemplateOutlet="download; context: { $implicit: attachment }" />
        </li>
      }
    </ul>

    @if (opened(); as attachment) {
      <!-- The video, with many stops of its own, stays between the first and the last control. -->
      <app-modal wide [heading]="attachment.name" (closed)="close()">
        <p><button type="button" class="button-secondary" (click)="close()">Fechar</button></p>
        @if (failed()) {
          <p role="alert" class="notice">
            O navegador não conseguiu mostrar este arquivo. Use o botão Baixar.
          </p>
        } @else if (attachment.kind === 'IMAGE') {
          <img
            class="mx-auto max-h-[60vh] max-w-full"
            [src]="attachment.download_url"
            [alt]="'Imagem anexada: ' + attachment.name"
            (error)="failed.set(true)"
          />
        } @else {
          <video
            class="mx-auto max-h-[60vh] w-full"
            controls
            preload="metadata"
            [src]="attachment.download_url"
            (error)="failed.set(true)"
          ></video>
        }
        <p class="mb-0">
          <ng-container *ngTemplateOutlet="download; context: { $implicit: attachment }" />
        </p>
      </app-modal>
    }

    <ng-template #download let-attachment>
      <a class="button-secondary" download [href]="attachment.download_url"
        >Baixar<span class="sr-only"> {{ attachment.name }}</span></a
      >
    </ng-template>
  `,
})
export class Attachments {
  readonly attachments = input.required<Attachment[]>();

  protected readonly size = formatSize;
  protected readonly opened = signal<Attachment | null>(null);
  /** The browser could not show the content, as with some MOV files (D-90). */
  protected readonly failed = signal(false);

  protected type(attachment: Attachment): string {
    return TYPES[attachment.mime_type] ?? attachment.kind;
  }

  protected open(attachment: Attachment): void {
    this.failed.set(false);
    this.opened.set(attachment);
  }

  protected close(): void {
    this.opened.set(null);
  }
}

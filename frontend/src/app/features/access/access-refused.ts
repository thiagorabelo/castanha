import { Component, computed, inject } from '@angular/core';
import { toSignal } from '@angular/core/rxjs-interop';
import { ActivatedRoute, RouterLink } from '@angular/router';

import { SWITCH_ACCOUNT_URL } from '../../core/session';
import { LoginLink } from '../../shared/login-link';
import { PageBand } from '../../shared/page-band/page-band';
import { AccessPanel } from './access-panel';

/** The reasons that only the Laboratório, or another account, can solve. */
const REFUSED = ['dominio', 'cadastro', 'desativado'];

/** Public page where the login ends when it is refused (FR-001, FR-107 to FR-109). */
@Component({
  selector: 'app-access-refused',
  imports: [AccessPanel, LoginLink, PageBand, RouterLink],
  template: `
    <app-page-band [heading]="title()" current="Acesso" />
    <app-access-panel>
      @switch (reason()) {
        @case ('dominio') {
          <p>
            O Castanha só aceita a conta institucional do TRE-PI, e a conta usada é de fora dele.
          </p>
          <p>
            Esta tentativa foi registrada com o e-mail usado, a data e a hora. Veja como esse dado é
            tratado na <a routerLink="/privacidade">página de privacidade</a>.
          </p>
          <p class="mt-6"><a class="button" [href]="switchAccountUrl">Entrar com outra conta</a></p>
        }
        @case ('cadastro') {
          <p>O e-mail da sua conta já está ligado a outro cadastro do Castanha.</p>
          <p>
            Procure o Laboratório de Inovação Cajuína LAB, que pode liberar o e-mail para você
            entrar.
          </p>
        }
        @case ('desativado') {
          <p>O seu cadastro no Castanha está desativado.</p>
          <p>
            Procure o Laboratório de Inovação Cajuína LAB para reativar o cadastro, se precisar
            voltar a usar o Castanha.
          </p>
        }
        @default {
          <p>Tente de novo em alguns minutos. Se o problema continuar, procure a TI do TRE-PI.</p>
          <p class="mt-6"><app-login-link /></p>
        }
      }
    </app-access-panel>
  `,
})
export class AccessRefused {
  private readonly params = toSignal(inject(ActivatedRoute).queryParamMap);
  protected readonly reason = computed(() => this.params()?.get('motivo'));
  protected readonly title = computed(() =>
    REFUSED.includes(this.reason() ?? '')
      ? 'Acesso não permitido'
      : 'Não foi possível concluir a entrada',
  );
  protected readonly switchAccountUrl = SWITCH_ACCOUNT_URL;
}

import { Component, computed, inject } from '@angular/core';
import { toSignal } from '@angular/core/rxjs-interop';
import { ActivatedRoute, RouterLink } from '@angular/router';

import { SWITCH_ACCOUNT_URL } from '../../core/session';
import { LoginLink } from '../../shared/login-link';
import { PageBand } from '../../shared/page-band/page-band';

/** The reasons that only the TI, or another account, can solve. */
const REFUSED = ['dominio', 'cadastro', 'desativado'];

/** Public page where the login ends when it is refused (FR-001, FR-107 to FR-109). */
@Component({
  selector: 'app-access-refused',
  imports: [LoginLink, PageBand, RouterLink],
  template: `
    <app-page-band [heading]="title()" current="Acesso" />
    <div class="wrap pt-6 pb-14">
      @switch (reason()) {
        @case ('dominio') {
          <p>
            O catálogo só aceita a conta institucional do TRE-PI, e a conta usada é de fora dele.
          </p>
          <p>
            Esta tentativa foi registrada com o e-mail usado, a data e a hora. Veja como esse dado é
            tratado na <a routerLink="/privacidade">página de privacidade</a>.
          </p>
          <p><a class="button" [href]="switchAccountUrl">Entrar com outra conta</a></p>
        }
        @case ('cadastro') {
          <p>O e-mail da sua conta já está ligado a outro cadastro do catálogo.</p>
          <p>Procure a TI do TRE-PI, que pode liberar o e-mail para você entrar.</p>
        }
        @case ('desativado') {
          <p>O seu cadastro no catálogo está desativado.</p>
          <p>Procure a TI do TRE-PI se precisar voltar a usar o catálogo.</p>
        }
        @default {
          <p>Tente de novo em alguns minutos. Se o problema continuar, procure a TI do TRE-PI.</p>
          <app-login-link />
        }
      }
    </div>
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

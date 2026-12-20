import { provideHttpClient, withInterceptors, withXsrfConfiguration } from '@angular/common/http';
import {
  ApplicationConfig,
  Injectable,
  inject,
  provideAppInitializer,
  provideBrowserGlobalErrorListeners,
} from '@angular/core';
import { Title } from '@angular/platform-browser';
import {
  RouterStateSnapshot,
  TitleStrategy,
  provideRouter,
  withComponentInputBinding,
} from '@angular/router';

import { routes } from './app.routes';
import { XSRF_CONFIG, sessionInterceptor } from './core/http';
import { SessionService } from './core/session';

@Injectable()
class CatalogTitle extends TitleStrategy {
  private readonly title = inject(Title);

  override updateTitle(state: RouterStateSnapshot): void {
    this.title.setTitle(`${this.buildTitle(state)} | Catálogo de Ideias de Inovação do TRE-PI`);
  }
}

export const appConfig: ApplicationConfig = {
  providers: [
    provideBrowserGlobalErrorListeners(),
    provideHttpClient(withXsrfConfiguration(XSRF_CONFIG), withInterceptors([sessionInterceptor])),
    provideAppInitializer(() => inject(SessionService).load()),
    provideRouter(routes, withComponentInputBinding()),
    { provide: TitleStrategy, useClass: CatalogTitle },
  ],
};

import { inject } from '@angular/core';
import { CanActivateFn, Router } from '@angular/router';

import { Me } from './api.types';
import { BrowserNavigation } from './browser-navigation';
import { LOGIN_URL, SessionService } from './session';

/** Sends anonymous visitors to the login and brings them back to the same address. */
export const authGuard: CanActivateFn = (_route, state) => {
  const session = inject(SessionService);
  if (session.me()) {
    return true;
  }
  if (!session.unavailable()) {
    inject(BrowserNavigation).open(`${LOGIN_URL}?next=${encodeURIComponent(state.url)}`);
  }
  return false;
};

function roleGuard(allows: (me: Me) => boolean): CanActivateFn {
  return () => {
    const me = inject(SessionService).me();
    return (me !== null && allows(me)) || inject(Router).parseUrl('/sem-permissao');
  };
}

/** Use after `authGuard`. */
export const labGuard = roleGuard((me) => me.is_lab);
/** Management or Laboratório (FR-080). */
export const dashboardGuard = roleGuard((me) => me.is_management || me.is_lab);

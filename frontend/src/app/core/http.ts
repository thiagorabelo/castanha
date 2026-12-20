import { HttpContextToken, HttpErrorResponse, HttpInterceptorFn } from '@angular/common/http';
import { inject } from '@angular/core';
import { tap } from 'rxjs';

import { SessionService } from './session';

/** Django's CSRF names; Angular adds the header to same-origin writes only. */
export const XSRF_CONFIG = { cookieName: 'csrftoken', headerName: 'X-CSRFToken' };

/** Marks the requests that only ask whether there is a session: their 401 is an answer. */
export const SESSION_PROBE = new HttpContextToken(() => false);

/** Any other 401 means that the session ended while the person was using a page (FR-009). */
export const sessionInterceptor: HttpInterceptorFn = (request, next) => {
  if (request.context.get(SESSION_PROBE)) {
    return next(request);
  }
  const session = inject(SessionService);
  return next(request).pipe(
    tap({
      error: (error: unknown) => {
        if (error instanceof HttpErrorResponse && error.status === 401) {
          session.expired.set(true);
        }
      },
    }),
  );
};

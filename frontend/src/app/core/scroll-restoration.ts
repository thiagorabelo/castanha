import { Injectable, inject } from '@angular/core';
import { NavigationStart, Router, Scroll } from '@angular/router';

/** What shows that the person is already moving on their own. */
const PERSON_ACTS = ['wheel', 'touchstart', 'pointerdown', 'keydown'];

/**
 * On "back", the router resumes the position as soon as the screen changes, but the lists arrive
 * from the API afterwards and until then the page is too short. This waits for the page to be tall
 * enough, unless the person acts first or leaves (D-93, R211).
 */
@Injectable({ providedIn: 'root' })
export class ScrollRestoration {
  private readonly router = inject(Router);
  private stop: () => void = () => undefined;

  start(): void {
    this.router.events.subscribe((event) => {
      if (event instanceof NavigationStart) {
        this.stop();
      } else if (event instanceof Scroll && event.position) {
        this.resume(event.position);
      }
    });
  }

  private resume([left, top]: [number, number]): void {
    this.stop();
    const root = document.documentElement;
    const sizes = new ResizeObserver(() => {
      if (root.scrollHeight - root.clientHeight >= top) {
        this.stop();
        window.scrollTo(left, top);
      }
    });
    this.stop = () => {
      sizes.disconnect();
      PERSON_ACTS.forEach((name) => window.removeEventListener(name, this.stop));
      this.stop = () => undefined;
    };
    PERSON_ACTS.forEach((name) => window.addEventListener(name, this.stop, { passive: true }));
    sizes.observe(document.body);
  }
}

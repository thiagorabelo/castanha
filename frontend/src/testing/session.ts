import { provideHttpClient, withInterceptors, withXsrfConfiguration } from '@angular/common/http';
import { provideHttpClientTesting } from '@angular/common/http/testing';

import { Me, PublicConfig } from '../app/core/api.types';
import { XSRF_CONFIG, sessionInterceptor } from '../app/core/http';

export const CONFIG: PublicConfig = {
  max_attachments: 5,
  max_image_pdf_bytes: 20971520,
  max_video_bytes: 209715200,
  accepted_types: ['application/pdf'],
  privacy_contact: 'encarregado@tre-pi.example',
  email_retention_days: 90,
  access_refusal_retention_days: 45,
  ai_provider_notice: 'Provedor X, que não guarda o conteúdo.',
  login_provider: 'KEYCLOAK',
};

export function person(overrides: Partial<Me> = {}): Me {
  return {
    id: '1',
    name: 'Servidor Um',
    email: 'servidor1@tre-pi.example',
    is_lab: false,
    is_management: false,
    is_active: true,
    ...overrides,
  };
}

/** The real HTTP pipeline of the application over a fake backend. */
export const httpProviders = [
  provideHttpClient(withXsrfConfiguration(XSRF_CONFIG), withInterceptors([sessionInterceptor])),
  provideHttpClientTesting(),
];

// Schemas of contracts/api.md.

export type LoginProvider = 'KEYCLOAK' | 'GOOGLE';

export interface PublicConfig {
  max_attachments: number;
  max_image_pdf_bytes: number;
  max_video_bytes: number;
  accepted_types: string[];
  privacy_contact: string;
  email_retention_days: number;
  access_refusal_retention_days: number;
  ai_provider_notice: string;
  login_provider: LoginProvider;
}

export interface Me {
  id: string;
  name: string;
  email: string;
  is_lab: boolean;
  is_management: boolean;
  is_active: boolean;
}

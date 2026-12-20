# 0003 — Anexos limpos no recebimento e entregues só pelo backend

- **Situação**: aceita
- **Data**: 2026-12-17, atualizada em 2026-12-18 (recusa quando a limpeza falha)
- **Referências**: FR-012 a FR-014, FR-021, FR-028, FR-029; research R5, R13

## Contexto

Ideias aceitam PDF, imagem e vídeo. Um anexo pode trazer metadados que identificam o autor (Author
de PDF, EXIF de foto, assinatura digital), pode ser um arquivo malicioso disfarçado (HTML com
extensão `.png`) e não pode ser baixado por quem não vê a ideia, como no caso de um rascunho ou de
uma ideia ocultada. O nome original do arquivo também pode identificar o autor.

## Decisão

- **Tipo pelo conteúdo**: `python-magic` (libmagic) com uma lista de tipos permitidos (PDF, JPEG,
  PNG, WebP, MP4, WebM e MOV). Extensão e `Content-Type` enviados são ignorados; SVG e HTML são
  recusados. O arquivo também precisa abrir no parser do seu tipo.
- **Limpeza antes de gravar**: Pillow regrava imagens sem EXIF, XMP nem GPS. `pikepdf` remove
  `/Info`, XMP, anexos embutidos, JavaScript, autor de anotações, metadados de imagens internas e
  assinaturas. Só a versão limpa é gravada. Se a limpeza falhar, o envio é recusado
  (`422 metadata_not_removable`). Vídeos não são limpos, e a interface avisa o autor.
- **Nomes**: a chave no storage é aleatória (`attachments/<uuid4>`). Terceiros veem
  `anexo-<8 hex>.<ext>`; o nome original só vai ao autor e ao Laboratório.
- **Storage**: bucket S3 privado no Silo (`django-storages` + `boto3`).
- **Entrega só pelo backend**: `GET /api/v1/attachments/{id}/download` confere a permissão no
  momento do pedido e transmite o objeto em *streaming*, com `Range`. Os cabeçalhos são sempre
  `Content-Disposition: attachment`, o tipo verificado, `X-Content-Type-Options: nosniff`,
  `Content-Security-Policy: default-src 'none'; sandbox` e `Cache-Control: private, no-store`.
  Nenhuma URL pré-assinada chega ao navegador.

## Consequências

- Nunca existe no storage uma cópia com metadados.
- Ocultar uma ideia corta o acesso aos anexos a partir do pedido seguinte.
- O backend carrega o tráfego dos downloads. Com uso interno e poucos vídeos, cabe no processo web;
  se pesar, o nginx pode servir o arquivo por `X-Accel-Redirect` sem mudar o contrato.
- Arquivos de rascunhos excluídos e anexos removidos são apagados do storage.

## Alternativas consideradas

- **URLs pré-assinadas**: não permitem nome por quem pede, `nosniff` nem CSP, e continuam válidas
  depois de a ideia ser ocultada.
- **Limpar só no download**: manteria no storage uma cópia com metadados.
- **Biblioteca `filetype`**: detecta pior conteúdo textual, como HTML.
- **ExifTool**: binário externo; Pillow e pikepdf bastam para PDF e imagem.

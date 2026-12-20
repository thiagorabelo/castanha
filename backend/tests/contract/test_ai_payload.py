"""What leaves the system (T045; contracts/ai-evaluation.md, FR-017, SC-007)."""

import base64
import io
import json

import pytest
from PIL import Image

from apps.ai_evaluation import client
from apps.ai_evaluation.payload import build_ai_payload
from apps.ideas.models import IdeaStatus
from tests.factories import IdeaFactory, UserFactory
from tests.fixtures import files
from tests.support.ai import clear_last_request, last_request, use_stub

pytestmark = pytest.mark.django_db


@pytest.fixture
def idea(attach):
    author = UserFactory(
        full_name="Zenobia Quaresma",
        username="zquaresma",
        email="zquaresma@tre-pi.example",
        oidc_sub="sub-unico-do-autor",
    )
    idea = IdeaFactory(
        author=author,
        title="Painel de filas",
        description="Mostra a espera no atendimento.",
        status=IdeaStatus.IN_REVIEW,
        vote_count=7,
        vote_sum=29,
    )
    attach(idea, files.pdf("Texto do anexo"), original_name="zenobia.pdf")
    attach(
        idea,
        files.plain_image("PNG"),
        original_name="zenobia.png",
        display_name="anexo-imagem.png",
        mime_type="image/png",
        kind="IMAGE",
    )
    attach(
        idea,
        files.MP4,
        original_name="zenobia.mp4",
        display_name="anexo-video.mp4",
        mime_type="video/mp4",
        kind="VIDEO",
    )
    return idea


def sent(idea):
    clear_last_request()
    client.evaluate(build_ai_payload(idea))
    return last_request()


@pytest.mark.parametrize("structured", [True, False])
@pytest.mark.parametrize("vision", [True, False])
def test_only_the_allowed_content_is_sent(settings, idea, structured, vision):
    use_stub(settings, AI_STRUCTURED_OUTPUTS=structured, AI_SUPPORTS_VISION=vision)
    request = sent(idea)
    text = json.dumps(request, ensure_ascii=False)
    for allowed in (idea.title, idea.description, "Texto do anexo"):
        assert allowed in text

    author = idea.author
    attachments = list(idea.attachments.all())
    forbidden = [
        "Zenobia", "Quaresma", "zenobia", author.username, author.email, author.oidc_sub,
        str(author.pk), str(idea.pk), idea.status, "Em avaliação", str(idea.published_at.year),
        *(str(item.pk) for item in attachments),
        *(item.storage_key for item in attachments),
    ]  # fmt: skip
    for value in forbidden:
        assert value not in text, value

    # Nothing besides the messages and the parameters of the contract.
    assert set(request) == {"model", "messages", "response_format", "temperature"}
    assert [message["role"] for message in request["messages"]] == ["system", "user"]
    kind = "json_schema" if structured else "json_object"
    assert request["response_format"]["type"] == kind
    content = request["messages"][1]["content"]
    if vision:
        [_, image] = content
        encoded = image["image_url"]["url"].split("base64,")[1]
        assert Image.open(io.BytesIO(base64.b64decode(encoded))).size == (8, 8)
    else:
        assert isinstance(content, str)


def test_skipped_attachments(settings, idea, attach):
    use_stub(settings)
    blank = attach(idea, files.blank_pdf(), display_name="anexo-vazio.pdf")
    broken = attach(idea, b"%PDF-1.7 lixo", display_name="anexo-ruim.pdf")
    payload = build_ai_payload(idea)
    assert payload.skipped == [
        "anexo-imagem.png",
        "anexo-video.mp4",
        blank.display_name,
        broken.display_name,
    ]
    assert payload.images == []
    settings.AI_SUPPORTS_VISION = True
    assert "anexo-imagem.png" not in build_ai_payload(idea).skipped


def test_pdf_text_is_truncated(settings, attach):
    use_stub(settings, AI_PDF_MAX_CHARS=50)
    idea = IdeaFactory()
    attach(idea, files.pdf("x" * 40, pages=5))
    assert build_ai_payload(idea).text.count("x" * 10) <= 5
    assert 40 <= build_ai_payload(idea).text.count("x") <= 55

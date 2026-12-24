"""Fills a development database with published ideas, to try the catalog at scale (SC-009).

Not for production: the authors are made-up people on the reserved `.example` domain.
"""

import random
from datetime import timedelta

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import User
from apps.ideas.models import Idea, IdeaStatus

AUTHORS = 50
BATCH = 1000
STATUSES = [
    (IdeaStatus.IN_REVIEW, 50),
    (IdeaStatus.REVIEW_CLOSED, 15),
    (IdeaStatus.SENT_TO_MANAGEMENT, 10),
    (IdeaStatus.PRIORITIZED, 10),
    (IdeaStatus.IN_EXECUTION, 5),
    (IdeaStatus.IMPLEMENTED, 5),
    (IdeaStatus.ARCHIVED, 5),
]
SUBJECTS = [
    "atendimento",
    "filas",
    "inovação",
    "gestão",
    "processos",
    "relatórios",
    "reuniões",
    "documentos",
    "sistema",
    "painel",
    "cartório",
    "eleitor",
    "urna",
    "capacitação",
    "sustentabilidade",
    "acessibilidade",
]
ACTIONS = [
    "Melhorar",
    "Automatizar",
    "Simplificar",
    "Digitalizar",
    "Integrar",
    "Reduzir o tempo de",
    "Acompanhar",
    "Padronizar",
]
DETAILS = [
    "Hoje o trabalho é feito à mão e leva muito tempo.",
    "As informações ficam espalhadas em várias planilhas.",
    "Os servidores perdem horas com retrabalho.",
    "Várias unidades já pediram algo parecido.",
    "A mudança não exige compra de equipamentos.",
    "Traria mais transparência para o público.",
]


class Command(BaseCommand):
    help = "Creates published ideas with votes and statuses, for tests of scale."

    def add_arguments(self, parser):
        parser.add_argument("--count", type=int, default=5000, help="how many ideas to add")

    def handle(self, *args, count: int, **options):
        if count < 1:
            raise CommandError("--count must be a positive number.")
        rng = random.Random()  # noqa: S311 - test data, not a secret
        authors = self._authors()
        statuses = [status for status, weight in STATUSES for _ in range(weight)]
        now = timezone.now()
        created = 0
        with transaction.atomic():
            while created < count:
                size = min(BATCH, count - created)
                Idea.objects.bulk_create(
                    [self._idea(rng, authors, statuses, now) for _ in range(size)]
                )
                created += size
        self.stdout.write(f"{created} ideas created.")

    def _authors(self):
        existing = list(User.objects.filter(username__startswith="seed-"))
        missing = [n for n in range(AUTHORS) if f"seed-{n}" not in {u.username for u in existing}]
        User.objects.bulk_create(
            [
                User(
                    oidc_sub=f"seed-sub-{n}",
                    username=f"seed-{n}",
                    full_name=f"Pessoa de Teste {n}",
                    email=f"seed-{n}@tre-pi.example",
                    password="!",  # noqa: S106 - unusable password
                )
                for n in missing
            ]
        )
        return list(User.objects.filter(username__startswith="seed-"))

    @staticmethod
    def _idea(rng, authors, statuses, now):
        subjects = rng.sample(SUBJECTS, 3)
        status = rng.choice(statuses)
        votes = rng.choice([0, 0, 1, 2, 3, 5, 8, 13])
        revealed = status not in (IdeaStatus.IN_REVIEW, IdeaStatus.DRAFT)
        published_at = now - timedelta(minutes=rng.randint(0, 60 * 24 * 365))
        return Idea(
            author=rng.choice(authors),
            title=f"{rng.choice(ACTIONS)} {subjects[0]} e {subjects[1]}",
            description=" ".join(
                [f"Proposta sobre {', '.join(subjects)}."] + rng.sample(DETAILS, 3)
            ),
            status=status,
            published_at=published_at,
            author_revealed=revealed,
            revealed_at=published_at if revealed else None,
            vote_count=votes,
            vote_sum=sum(rng.randint(1, 5) for _ in range(votes)),
        )

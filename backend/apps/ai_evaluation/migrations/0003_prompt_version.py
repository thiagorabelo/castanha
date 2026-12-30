import django.db.models.deletion
import django.utils.timezone
from django.conf import settings
from django.db import migrations, models

# Written here, and not imported, so that it does not change if the code changes (R305).
INITIAL_TEXT = """\
Você avalia propostas de inovação de um tribunal eleitoral. Dê notas inteiras de 0 a 5 para:
- custo (cost_score): 5 = muito barato;
- viabilidade técnica (feasibility_score): 5 = muito viável;
- execução (execution_score): 5 = executável em pouco tempo.
Escreva também sugestões objetivas para melhorar a proposta (suggestions), em texto simples, com \
até 3.000 caracteres."""


def create_first_version(apps, schema_editor):
    """Every evaluation that ever started used this text.

    `started_at` cannot tell which ones: it is empty in the failures by timeout.
    """
    # The table is new, so the sequence gives the number 1.
    first = apps.get_model("ai_evaluation", "PromptVersion").objects.create(
        text=INITIAL_TEXT, is_active=True
    )
    apps.get_model("ai_evaluation", "AIEvaluation").objects.filter(
        status__in=["DONE", "RUNNING", "FAILED"]
    ).update(prompt_version=first)


class Migration(migrations.Migration):

    dependencies = [
        ('ai_evaluation', '0002_alter_aievaluation_options_and_more'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='PromptVersion',
            fields=[
                ('number', models.BigAutoField(primary_key=True, serialize=False, verbose_name='número')),
                ('text', models.TextField(verbose_name='texto')),
                ('created_at', models.DateTimeField(default=django.utils.timezone.now, verbose_name='criada em')),
                ('is_active', models.BooleanField(default=False, verbose_name='ativa')),
                ('author', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='+', to=settings.AUTH_USER_MODEL, verbose_name='autor')),
            ],
            options={
                'verbose_name': 'versão do prompt',
                'verbose_name_plural': 'versões do prompt',
                'constraints': [models.UniqueConstraint(condition=models.Q(('is_active', True)), fields=('is_active',), name='promptversion_one_active')],
            },
        ),
        migrations.AddField(
            model_name='aievaluation',
            name='prompt_version',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='evaluations', to='ai_evaluation.promptversion', verbose_name='versão do prompt'),
        ),
        migrations.RunPython(create_first_version, migrations.RunPython.noop),
    ]

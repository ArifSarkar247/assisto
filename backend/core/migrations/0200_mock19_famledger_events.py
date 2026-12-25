# mock19 (board row 10, owner mockup 19): append-only audit of the shared
# family ledger (who added / edited / removed / settled what, when).
# Additive only: one new table + one index.
import django.db.models.deletion
import django.utils.timezone
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0195_rel1718_create_idem_key'),
    ]

    operations = [
        migrations.CreateModel(
            name='FamLedgerEvent',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('kind', models.CharField(choices=[('added', 'added'), ('edited', 'edited'), ('removed', 'removed'), ('settled', 'settled')], max_length=10)),
                ('at', models.DateTimeField(default=django.utils.timezone.now)),
                ('amount_poisha', models.BigIntegerField(default=0)),
                ('before', models.JSONField(blank=True, default=dict)),
                ('after', models.JSONField(blank=True, default=dict)),
                ('actor', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='+', to=settings.AUTH_USER_MODEL)),
                ('expense', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='+', to='core.famexpense')),
                ('family', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='ledger_events', to='core.fcfamily')),
            ],
            options={
                'ordering': ['-at', '-id'],
                'indexes': [models.Index(fields=['family', 'at'], name='core_famlev_fam_at_idx')],
            },
        ),
    ]

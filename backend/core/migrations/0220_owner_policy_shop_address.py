# sales-setup (REMAINING_WORK new-2): OwnerPolicy.shop_address (the shop's own
# address for the AI sales agent, instead of a guess from the FAQ) and
# OwnerPolicy.setup_skipped (setup-interview questions answered "later").
# Additive columns with defaults; safe to deploy before any app change.
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0218_vault_phone_first_backup_kind'),
    ]

    operations = [
        migrations.AddField(
            model_name='ownerpolicy',
            name='shop_address',
            field=models.CharField(blank=True, default='', max_length=200),
        ),
        migrations.AddField(
            model_name='ownerpolicy',
            name='setup_skipped',
            field=models.JSONField(blank=True, default=list),
        ),
    ]

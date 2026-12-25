# vault-phone-first (owner 017, 25 Dec): VaultKeyWrap.kind gains "backup"
# (the document key sealed on the phone under scrypt(backup passphrase)).
# Choices only — no database change (additive, safe to deploy before the app).
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0195_rel1718_create_idem_key'),
    ]

    operations = [
        migrations.AlterField(
            model_name='vaultkeywrap',
            name='kind',
            field=models.CharField(choices=[('recovery', 'recovery code'), ('helper', 'trusted person'), ('backup', 'backup passphrase')], max_length=12),
        ),
    ]

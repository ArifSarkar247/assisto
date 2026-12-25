# cctv-a (owner decision 016, 24 Dec): a clip is no longer deleted by one
# watch; the owner can delete it early -> status "deleted". Choices only
# (no schema change on PostgreSQL / SQLite).
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0195_rel1718_create_idem_key"),
    ]

    operations = [
        migrations.AlterField(
            model_name="shopeventclip",
            name="status",
            field=models.CharField(choices=[("ready", "ready"), ("viewed", "viewed"),
                                            ("expired", "expired"), ("deleted", "deleted")],
                                   default="ready", max_length=8),
        ),
    ]

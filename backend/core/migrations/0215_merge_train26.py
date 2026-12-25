# Merge migration (train26, 25 Dec): joins 0209 (official prices, TCB) with
# the train25 merge. No schema change.
from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0209_official_price"),
        ("core", "0214_merge_train25"),
    ]

    operations = []

# Merge migration (train27, 25 Dec): joins remote support + meetings (0204)
# with the train26 merge. No schema change.
from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0204_merge_meetings_remote_support"),
        ("core", "0215_merge_train26"),
    ]

    operations = []

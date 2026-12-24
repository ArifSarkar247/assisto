# speed4252 (rows 42-52 speed): additive index only — PaCollectionItem by
# collection alone (reads across all users of one collection, e.g. the
# safe-plans school cover of a child, device-link pairings). 0186-0193 are
# reserved for other branches.
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0185_share_envelope'),
    ]

    operations = [
        migrations.AddIndex(
            model_name='pacollectionitem',
            index=models.Index(fields=['collection'], name='core_paitem_coll_idx'),
        ),
    ]

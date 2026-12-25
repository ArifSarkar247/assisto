# Merge migration (24 Dec): joins the meetings (0201) and remote-support
# (0203) branches, both chained from 0195_rel1718_create_idem_key.
# No operations; additive by definition.
from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0201_meetings'),
        ('core', '0203_remote_support'),
    ]

    operations = []

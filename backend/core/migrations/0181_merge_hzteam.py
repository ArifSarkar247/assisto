# Merge migration (b385): the b333 line's 0179_merge_halaladz and main's
# 0180_hzteam (which depends on 0174_halaladz and is already applied in
# production). No schema change.
from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0179_merge_halaladz"),
        ("core", "0180_hzteam"),
    ]

    operations = []

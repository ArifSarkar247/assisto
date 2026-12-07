# Merge migration: main's 0174_halaladz (applied in production first) and
# b331's 0174_traindata..0178_gap_kidswatch line. No operations.
from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0174_halaladz"),
        ("core", "0178_gap_kidswatch"),
    ]

    operations = []

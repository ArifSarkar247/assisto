# Merge migration (train25, 25 Dec): joins the additive leaves that each
# depended on 0195. No schema change.
from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0196_mock01_21_train_travel"),
        ("core", "0199_mock0820_offer_codes_seller_docs"),
        ("core", "0200_mock19_famledger_events"),
        ("core", "0202_legacy_inactivity"),
        ("core", "0210_cctva_clip_deleted_status"),
        ("core", "0213_lpteach"),
    ]

    operations = []

# Merge migration (train36, 26 Dec): joins the four new leaves from the
# 79-84 branches (shop offers, shop address, vehicle sale, farm listing),
# each built on 0218. No schema change.
from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0219_shop_offers_public"),
        ("core", "0220_owner_policy_shop_address"),
        ("core", "0221_vehicle_sale"),
        ("core", "0222_farm_listing"),
    ]

    operations = []

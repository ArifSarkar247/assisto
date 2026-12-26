# shop-offers (REMAINING_WORK new-1, mockup 80): a verified shop's own offer
# code shown on the public Offers page. Additive table only; the feature stays
# behind the switch shop_offers_public (off) until the owner's yes on mockup 80.
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0218_vault_phone_first_backup_kind'),
    ]

    operations = [
        migrations.CreateModel(
            name='ShopOffer',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('title', models.CharField(max_length=80)),
                ('category', models.CharField(blank=True, default='', max_length=16)),
                ('division', models.CharField(blank=True, default='', max_length=16)),
                ('area', models.CharField(blank=True, default='', max_length=40)),
                ('state', models.CharField(default='live', max_length=8)),
                ('verified_at', models.DateTimeField()),
                ('reporters', models.JSONField(blank=True, default=list)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('business', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='public_offers', to='core.businessprofile')),
                ('code', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='public', to='core.offercode')),
                ('created_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='+', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'ordering': ['-created_at'],
                'indexes': [models.Index(fields=['state', 'division'], name='shop_offer_state_div')],
                'constraints': [models.UniqueConstraint(fields=('code',), name='shop_offer_one_per_code')],
            },
        ),
    ]

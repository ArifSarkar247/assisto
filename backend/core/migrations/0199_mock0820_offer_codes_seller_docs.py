# mock08-20 (owner mockups 08 + 20, board rows 23 / 24): Prochar offer codes
# + honest order attribution, and Market seller verification documents
# (encrypted at rest). Additive only.
import django.db.models.deletion
import django.utils.timezone
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0195_rel1718_create_idem_key'),
    ]

    operations = [
        migrations.AddField(
            model_name='marketseller',
            name='licence_verified',
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name='marketseller',
            name='verify_level',
            field=models.PositiveSmallIntegerField(default=0),
        ),
        migrations.CreateModel(
            name='OfferCode',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('code', models.CharField(max_length=12)),
                ('kind', models.CharField(default='flat', max_length=8)),
                ('amount', models.BigIntegerField(default=0)),
                ('max_discount', models.BigIntegerField(default=0)),
                ('min_order', models.BigIntegerField(default=0)),
                ('expires_at', models.DateTimeField(blank=True, null=True)),
                ('once_per_customer', models.BooleanField(default=True)),
                ('max_uses', models.PositiveIntegerField(default=0)),
                ('channel', models.CharField(blank=True, default='', max_length=12)),
                ('post_item_id', models.CharField(blank=True, default='', max_length=64)),
                ('post_title', models.CharField(blank=True, default='', max_length=120)),
                ('active', models.BooleanField(default=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('business', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='offer_codes', to='core.businessprofile')),
                ('created_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='+', to=settings.AUTH_USER_MODEL)),
                ('parent', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name='variants', to='core.offercode')),
            ],
            options={
                'ordering': ['-created_at'],
                'constraints': [models.UniqueConstraint(fields=('business', 'code'), name='offer_code_uniq_shop')],
            },
        ),
        migrations.CreateModel(
            name='OfferRedemption',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('customer_key', models.CharField(blank=True, default='', max_length=64)),
                ('subtotal', models.BigIntegerField(default=0)),
                ('discount', models.BigIntegerField(default=0)),
                ('total', models.BigIntegerField(default=0)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('business', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='+', to='core.businessprofile')),
                ('offer', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='redemptions', to='core.offercode')),
                ('order', models.OneToOneField(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name='offer_redemption', to='core.order')),
                ('root', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='+', to='core.offercode')),
                ('sale', models.OneToOneField(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name='offer_redemption', to='core.sale')),
            ],
            options={
                'ordering': ['-created_at'],
                'indexes': [models.Index(fields=['root', 'created_at'], name='offer_red_root_at'),
                            models.Index(fields=['root', 'customer_key'], name='offer_red_root_cust')],
            },
        ),
        migrations.CreateModel(
            name='MarketSellerDoc',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('step', models.CharField(max_length=12)),
                ('state', models.CharField(default='submitted', max_length=12)),
                ('file1', models.FileField(blank=True, default='', upload_to='mktverify/')),
                ('file2', models.FileField(blank=True, default='', upload_to='mktverify/')),
                ('mime1', models.CharField(blank=True, default='', max_length=40)),
                ('mime2', models.CharField(blank=True, default='', max_length=40)),
                ('wallet_provider', models.CharField(blank=True, default='', max_length=8)),
                ('wallet_number_enc', models.TextField(blank=True, default='')),
                ('wallet_last4', models.CharField(blank=True, default='', max_length=4)),
                ('wallet_proven_at', models.DateTimeField(blank=True, null=True)),
                ('note', models.CharField(blank=True, default='', max_length=300)),
                ('submitted_at', models.DateTimeField(default=django.utils.timezone.now)),
                ('reviewed_at', models.DateTimeField(blank=True, null=True)),
                ('purged_at', models.DateTimeField(blank=True, null=True)),
                ('reviewed_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='+', to=settings.AUTH_USER_MODEL)),
                ('seller', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='docs', to='core.marketseller')),
            ],
            options={
                'indexes': [models.Index(fields=['state', 'submitted_at'], name='mkt_doc_state_at')],
                'constraints': [models.UniqueConstraint(fields=('seller', 'step'), name='mkt_seller_doc_step')],
            },
        ),
    ]

# farm-listing (REMAINING_WORK new-6 part 3, mockup 83): farmers' listings +
# contact requests (phones shared only after the farmer accepts). Additive
# tables; behind the switch farmer_listing (off) until the owner's yes.
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0218_vault_phone_first_backup_kind'),
    ]

    operations = [
        migrations.CreateModel(
            name='FarmListing',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('kind', models.CharField(max_length=8)),
                ('title', models.CharField(max_length=80)),
                ('qty_text', models.CharField(blank=True, default='', max_length=40)),
                ('price_taka', models.PositiveIntegerField(default=0)),
                ('division', models.CharField(max_length=16)),
                ('district', models.CharField(blank=True, default='', max_length=40)),
                ('state', models.CharField(default='live', max_length=8)),
                ('reporters', models.JSONField(blank=True, default=list)),
                ('expires_at', models.DateTimeField()),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('owner', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='farm_listings', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'ordering': ['-created_at'],
                'indexes': [models.Index(fields=['state', 'division', 'kind'], name='farm_list_state_div')],
            },
        ),
        migrations.CreateModel(
            name='FarmContactRequest',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('note', models.CharField(blank=True, default='', max_length=200)),
                ('state', models.CharField(default='pending', max_length=10)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('decided_at', models.DateTimeField(blank=True, null=True)),
                ('listing', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='requests', to='core.farmlisting')),
                ('requester', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='farm_requests', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'ordering': ['-created_at'],
                'constraints': [models.UniqueConstraint(fields=('listing', 'requester'), name='farm_req_one_per_listing')],
            },
        ),
    ]

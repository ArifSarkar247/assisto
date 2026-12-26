# vehicle-sale (REMAINING_WORK new-11, mockup 84): sell a vehicle safely —
# the tracker moves to the buyer only when the buyer accepts. Additive table;
# behind the switch vehicle_safe_sale (off) until the owner's yes on mockup 84.
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0218_vault_phone_first_backup_kind'),
    ]

    operations = [
        migrations.CreateModel(
            name='VehicleSale',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('code', models.CharField(db_index=True, max_length=8)),
                ('token', models.CharField(max_length=48, unique=True)),
                ('state', models.CharField(default='open', max_length=10)),
                ('expires_at', models.DateTimeField()),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('buyer_ok_at', models.DateTimeField(blank=True, null=True)),
                ('accepted_at', models.DateTimeField(blank=True, null=True)),
                ('cut_verified_at', models.DateTimeField(blank=True, null=True)),
                ('tries', models.PositiveSmallIntegerField(default=0)),
                ('label', models.CharField(blank=True, default='', max_length=80)),
                ('buyer', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='vehicle_buys', to=settings.AUTH_USER_MODEL)),
                ('seller', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='vehicle_sales', to=settings.AUTH_USER_MODEL)),
                ('tracker', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='sales', to='core.vehicletracker')),
            ],
            options={
                'ordering': ['-created_at'],
                'indexes': [models.Index(fields=['tracker', 'state'], name='vehicle_sale_trk_state')],
            },
        ),
    ]

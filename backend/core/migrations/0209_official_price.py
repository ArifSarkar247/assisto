# vision-8 (24 Dec): owner-entered official market prices (TCB / DAM) for the
# price radar and the cost estimator. Additive: one new table, nothing else.
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0195_rel1718_create_idem_key'),
    ]

    operations = [
        migrations.CreateModel(
            name='OfficialPrice',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('source', models.CharField(choices=[('TCB', 'TCB'), ('DAM', 'DAM')], max_length=8)),
                ('item', models.CharField(max_length=80)),
                ('unit', models.CharField(blank=True, default='', max_length=40)),
                ('code', models.CharField(blank=True, default='', max_length=32)),
                ('market', models.CharField(blank=True, default='', max_length=80)),
                ('price_min', models.DecimalField(decimal_places=2, max_digits=10)),
                ('price_max', models.DecimalField(decimal_places=2, max_digits=10)),
                ('as_of', models.DateField()),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('updated_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='+', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'indexes': [models.Index(fields=['source', '-as_of'], name='core_offprice_src_asof')],
                'constraints': [models.UniqueConstraint(fields=('source', 'item', 'unit', 'as_of'), name='core_official_price_uniq')],
            },
        ),
    ]

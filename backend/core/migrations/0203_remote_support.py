# remote-support (row 60, P2 #14; mockup 04): "help on your phone" consent
# records over 1:1 Circle calls. Additive only: two new tables.
# Renumbered 24 Dec to 0203 for merge after main (0195); depends on
# 0195_rel1718_create_idem_key. If merged together with the meeting /
# legacy branches (0201 / 0202) the lead adds a merge migration.
from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0195_rel1718_create_idem_key'),
    ]

    operations = [
        migrations.CreateModel(
            name='RemoteSupportSession',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('asked_by', models.CharField(default='helper', max_length=6)),
                ('via', models.CharField(default='circle', max_length=6)),
                ('code', models.CharField(blank=True, db_index=True, max_length=6, null=True)),
                ('state', models.CharField(choices=[('asking', 'asking'), ('consent', 'consent'), ('live', 'live'), ('closed', 'closed')], default='asking', max_length=8)),
                ('end_reason', models.CharField(blank=True, default='', max_length=12)),
                ('ended_by', models.CharField(blank=True, default='', max_length=6)),
                ('covered', models.BooleanField(default=False)),
                ('free_call', models.BooleanField(default=False)),
                ('relay_min', models.PositiveIntegerField(default=0)),
                ('max_minutes', models.PositiveSmallIntegerField(default=30)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('expires_at', models.DateTimeField(blank=True, null=True)),
                ('accepted_at', models.DateTimeField(blank=True, null=True)),
                ('live_until', models.DateTimeField(blank=True, null=True)),
                ('ended_at', models.DateTimeField(blank=True, null=True)),
                ('call', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='+', to='core.callrecord')),
                ('helped', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='support_helped', to=settings.AUTH_USER_MODEL)),
                ('helper', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name='support_helping', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'ordering': ['-created_at', '-id'],
                'indexes': [models.Index(fields=['helped', 'state'], name='rs_helped_state'), models.Index(fields=['helper', 'state'], name='rs_helper_state')],
            },
        ),
        migrations.CreateModel(
            name='RemoteSupportLog',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('what', models.CharField(max_length=16)),
                ('at', models.DateTimeField(auto_now_add=True)),
                ('by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='+', to=settings.AUTH_USER_MODEL)),
                ('session', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='log', to='core.remotesupportsession')),
            ],
            options={
                'ordering': ['at', 'id'],
            },
        ),
    ]

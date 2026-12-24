# meetings (row 60, P2 #14; mockup 05): office / team meetings as a thin layer
# over GroupCall. Additive only: four new tables.
from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0195_rel1718_create_idem_key'),
    ]

    operations = [
        migrations.CreateModel(
            name='TeamMeeting',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('title', models.CharField(max_length=120)),
                ('kind', models.CharField(choices=[('voice', 'voice'), ('video', 'video')], default='video', max_length=8)),
                ('scheduled_at', models.DateTimeField(blank=True, null=True)),
                ('duration_min', models.PositiveSmallIntegerField(default=45)),
                ('code', models.CharField(max_length=8, unique=True)),
                ('waiting_room', models.BooleanField(default=True)),
                ('ai_notes', models.BooleanField(default=False)),
                ('state', models.CharField(default='scheduled', max_length=10)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('started_at', models.DateTimeField(blank=True, null=True)),
                ('ended_at', models.DateTimeField(blank=True, null=True)),
                ('host', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='meetings_hosted', to=settings.AUTH_USER_MODEL)),
                ('room', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='+', to='core.groupcall')),
            ],
            options={
                'ordering': ['-created_at'],
                'indexes': [models.Index(fields=['host', 'state'], name='mt_host_state')],
            },
        ),
        migrations.CreateModel(
            name='TeamMeetingParticipant',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('state', models.CharField(choices=[('host', 'host'), ('waiting', 'waiting'), ('admitted', 'admitted'), ('denied', 'denied'), ('removed', 'removed')], default='waiting', max_length=10)),
                ('in_call', models.BooleanField(default=False)),
                ('told_ai_at', models.DateTimeField(blank=True, null=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('admitted_at', models.DateTimeField(blank=True, null=True)),
                ('meeting', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='people', to='core.teammeeting')),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='meeting_seats', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'ordering': ['created_at', 'id'],
                'unique_together': {('meeting', 'user')},
            },
        ),
        migrations.CreateModel(
            name='TeamMeetingNote',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('text', models.CharField(max_length=500)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('meeting', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='note_lines', to='core.teammeeting')),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='+', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'ordering': ['created_at', 'id'],
            },
        ),
        migrations.CreateModel(
            name='TeamMeetingMinutes',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('lang', models.CharField(default='bn', max_length=2)),
                ('status', models.CharField(default='pending', max_length=8)),
                ('body', models.JSONField(blank=True, default=dict)),
                ('edited', models.BooleanField(default=False)),
                ('charged', models.PositiveIntegerField(default=0)),
                ('sent_at', models.DateTimeField(blank=True, null=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('created_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='+', to=settings.AUTH_USER_MODEL)),
                ('meeting', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='minutes', to='core.teammeeting')),
            ],
            options={
                'unique_together': {('meeting', 'lang')},
            },
        ),
    ]

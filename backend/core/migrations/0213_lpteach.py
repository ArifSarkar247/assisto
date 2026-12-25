# lpteach (owner 24 Dec inbox 004 C + 006): teaching-engine progress rows.
# Additive only: four new tables, nothing existing changes.
import django.db.models.deletion
import django.utils.timezone
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0195_rel1718_create_idem_key'),
    ]

    operations = [
        migrations.CreateModel(
            name='LtCard',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('lang', models.CharField(max_length=8)),
                ('level', models.CharField(max_length=8)),
                ('item_id', models.CharField(max_length=48)),
                ('box', models.PositiveSmallIntegerField(default=0)),
                ('due', models.DateField(db_index=True)),
                ('reps', models.PositiveIntegerField(default=0)),
                ('lapses', models.PositiveIntegerField(default=0)),
                ('mistake', models.BooleanField(default=False)),
                ('mistake_fixes', models.PositiveSmallIntegerField(default=0)),
                ('wrong_last', models.CharField(blank=True, default='', max_length=160)),
                ('wrong_mode', models.CharField(blank=True, default='', max_length=12)),
                ('mistake_at', models.DateTimeField(blank=True, null=True)),
                ('updated_at', models.DateTimeField(default=django.utils.timezone.now)),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='+', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'indexes': [models.Index(fields=['user', 'lang', 'due'], name='core_ltcard_due')],
                'constraints': [models.UniqueConstraint(fields=('user', 'item_id'), name='core_ltcard_user_item')],
            },
        ),
        migrations.CreateModel(
            name='LtLesson',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('lang', models.CharField(max_length=8)),
                ('level', models.CharField(max_length=8)),
                ('lesson_id', models.CharField(max_length=48)),
                ('data', models.JSONField(blank=True, default=dict)),
                ('started_at', models.DateTimeField(db_index=True, default=django.utils.timezone.now)),
                ('done_at', models.DateTimeField(blank=True, null=True)),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='+', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'constraints': [models.UniqueConstraint(fields=('user', 'lesson_id'), name='core_ltlesson_user_lesson')],
            },
        ),
        migrations.CreateModel(
            name='LtAttempt',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('lang', models.CharField(max_length=8)),
                ('level', models.CharField(max_length=8)),
                ('kind', models.CharField(max_length=8)),
                ('ref', models.CharField(max_length=48)),
                ('module', models.CharField(blank=True, default='', max_length=16)),
                ('started_at', models.DateTimeField(default=django.utils.timezone.now)),
                ('expires_at', models.DateTimeField()),
                ('submitted_at', models.DateTimeField(blank=True, null=True)),
                ('answers', models.JSONField(blank=True, default=dict)),
                ('score', models.FloatField(default=0)),
                ('total', models.FloatField(default=0)),
                ('pct', models.PositiveSmallIntegerField(default=0)),
                ('passed', models.BooleanField(default=False)),
                ('counted', models.BooleanField(default=False)),
                ('detail', models.JSONField(blank=True, default=dict)),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='+', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'indexes': [models.Index(fields=['user', 'lang', 'level', 'kind'], name='core_ltatt_user')],
            },
        ),
        migrations.CreateModel(
            name='LtDay',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('lang', models.CharField(max_length=8)),
                ('day', models.DateField()),
                ('cards', models.PositiveIntegerField(default=0)),
                ('goal', models.PositiveSmallIntegerField(default=20)),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='+', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'constraints': [models.UniqueConstraint(fields=('user', 'lang', 'day'), name='core_ltday_user_day')],
            },
        ),
    ]

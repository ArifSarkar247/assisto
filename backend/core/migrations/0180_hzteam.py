# hzteam (6 Dec): managed official profile (account switch) + HalalAdz
# publisher flag + "HalalAdz Help" bot. Integrator renumbers.
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0174_halaladz"),
    ]

    operations = [
        migrations.AddField(
            model_name="halaladzlink",
            name="is_publisher",
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name="halaladzofficial",
            name="help_group",
            field=models.ForeignKey(blank=True, null=True,
                                    on_delete=django.db.models.deletion.SET_NULL,
                                    related_name="+", to="core.communitygroup"),
        ),
        migrations.AddField(
            model_name="halaladzofficial",
            name="bot_user",
            field=models.ForeignKey(blank=True, null=True,
                                    on_delete=django.db.models.deletion.SET_NULL,
                                    related_name="+", to=settings.AUTH_USER_MODEL),
        ),
        migrations.CreateModel(
            name="HalalAdzBotQuestion",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True,
                                           serialize=False, verbose_name="ID")),
                ("state", models.CharField(default="", max_length=10)),
                ("confidence", models.FloatField(blank=True, null=True)),
                ("hz_question_id", models.BigIntegerField(blank=True, null=True)),
                ("polled_at", models.DateTimeField(blank=True, null=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("message", models.OneToOneField(
                    on_delete=django.db.models.deletion.CASCADE, related_name="+",
                    to="core.circlemessage")),
                ("reply", models.ForeignKey(
                    blank=True, null=True,
                    on_delete=django.db.models.deletion.SET_NULL, related_name="+",
                    to="core.circlemessage")),
            ],
        ),
        migrations.CreateModel(
            name="ManagedProfileManager",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True,
                                           serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("added_by", models.ForeignKey(
                    blank=True, null=True,
                    on_delete=django.db.models.deletion.SET_NULL, related_name="+",
                    to=settings.AUTH_USER_MODEL)),
                ("manager", models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name="manages_profiles", to=settings.AUTH_USER_MODEL)),
                ("profile", models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name="managed_by", to=settings.AUTH_USER_MODEL)),
            ],
            options={"unique_together": {("profile", "manager")}},
        ),
        migrations.CreateModel(
            name="ManagedSwitchLog",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True,
                                           serialize=False, verbose_name="ID")),
                ("action", models.CharField(max_length=12)),
                ("ip", models.CharField(blank=True, default="", max_length=45)),
                ("at", models.DateTimeField(auto_now_add=True)),
                ("manager", models.ForeignKey(
                    null=True, on_delete=django.db.models.deletion.SET_NULL,
                    related_name="+", to=settings.AUTH_USER_MODEL)),
                ("profile", models.ForeignKey(
                    null=True, on_delete=django.db.models.deletion.SET_NULL,
                    related_name="+", to=settings.AUTH_USER_MODEL)),
                ("session", models.ForeignKey(
                    blank=True, null=True,
                    on_delete=django.db.models.deletion.SET_NULL, related_name="+",
                    to="core.devicesession")),
            ],
            options={"ordering": ["-at"]},
        ),
    ]

"""seed_rel36 — the E2E seed for board row 36 (Task manager, cost-time
estimator, AI daily planner) reliability proofs, AFTER seed_reality +
seed_e2e. CI database only (throw-away user A of seed_reality).

    python manage.py seed_rel36 --settings=assisto_backend.settings_e2eproof --out x.json

For A (01700000001):
  * flags task_manager, ai_daily_planner, cost_estimator allow-listed;
  * a clean slate: A's task projects / tasks / "shared with me" index rows,
    saved estimates and planner prefs from earlier runs are deleted (the
    flows count server rows, so a re-run never sees old ones);
  * planner prefs: the whole day (00:00-23:55, no prayer blocks) so the
    seeded task gets a time block at any hour the job runs;
  * ONE open urgent task with no project and no due date (SEED_TITLE) ->
    today's plan must show it (flow r36_3).
Self-check -> --out (failed_critical); the workflow fails before the
emulator when red.
"""
import json

from django.core.management.base import BaseCommand

PHONE_A = "01700000001"
# no digits: the Bangla planner shows titles with Bangla digits
SEED_TITLE = "দোকানের ভাড়া দেওয়া — জরুরি কাজ"
FLAGS = ("task_manager", "ai_daily_planner", "cost_estimator")
CLEAN = ("tasks_projects", "tasks_items", "tasks_sharedin", "estimate/projects", "planner/prefs")


class Command(BaseCommand):
    help = "Seed the row-36 Task manager / estimator / planner E2E (CI only)."

    def add_arguments(self, parser):
        parser.add_argument("--out", default="seed_rel36.json")

    def handle(self, *args, **opts):
        from core import feature_flags as FF
        from core import views_p2plan as P
        from core.models import FeatureFlag, PaCollectionItem
        from core.phone import find_user

        a = find_user(PHONE_A)
        FF.ensure_seeded()

        def allow(key, users):
            row = FeatureFlag.objects.filter(key=key).first()
            if row is None:
                return False
            ids = list(row.allow_user_ids or [])
            for x in users:
                if x.id not in ids:
                    ids.append(x.id)
            row.allow_user_ids = ids
            row.save(update_fields=["allow_user_ids", "updated_at"])
            return True

        flags = {k: allow(k, [a]) for k in FLAGS}
        FF.invalidate()

        # ---- clean re-run
        removed = PaCollectionItem.objects.filter(user=a, collection__in=CLEAN).delete()[0]

        # ---- the whole day for the planner, then the one urgent task
        P.save_planner_prefs(a, {"day_start": "00:00", "day_end": "23:55", "prayer": False})
        task = PaCollectionItem.objects.create(
            user=a, collection=P.TASKS,
            data={"title": SEED_TITLE, "priority": "urgent", "status": "todo", "progress": 0,
                  "due": "", "repeat": "", "est_min": 15, "description": "", "assignee": ""})

        plan = P.build_plan(a)
        on_plan = [b["title"] for b in plan["blocks"]] + [u["title"] for u in plan["unscheduled"]]
        checks = {
            "flags exist": all(flags.values()),
            "flags on for A": all(FF.is_on(k, a, False) for k in FLAGS),
            "A starts with no projects": not PaCollectionItem.objects.filter(
                user=a, collection=P.PROJECTS).exists(),
            "A has exactly the seeded task": list(PaCollectionItem.objects.filter(
                user=a, collection=P.TASKS).values_list("id", flat=True)) == [task.id],
            "no saved estimates": not PaCollectionItem.objects.filter(
                user=a, collection="estimate/projects").exists(),
            "the urgent task is on today's plan": SEED_TITLE in on_plan,
        }
        failed = [k for k, v in checks.items() if not v]
        out = {"failed_critical": failed, "checks": checks, "user_a": a.pk, "task_id": task.pk,
               "seed_title": SEED_TITLE, "removed_rows": removed,
               "plan_blocks": len(plan["blocks"]), "plan_unscheduled": len(plan["unscheduled"])}
        with open(opts["out"], "w", encoding="utf-8") as fh:
            json.dump(out, fh, ensure_ascii=False, indent=1, default=str)
        self.stdout.write(json.dumps(out, ensure_ascii=False, default=str))

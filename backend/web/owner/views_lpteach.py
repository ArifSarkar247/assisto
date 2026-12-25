"""lpteach (owner 24 Dec, inbox 004 C + 006): Owner Admin -> Language course
progress. The content table (levels, units, lessons, items, validated %,
clean %, human-reviewed %, live or not) is computed live from the course
files by the same validators that gate the app; learner numbers are counts
only (no names, no per-person rows)."""
from django.db.models import Count
from django.views.decorators.http import require_http_methods

from . import security as S
from .base import owner_view, page


@require_http_methods(["GET"])
@owner_view()   # owner only: the owner's own course-progress tool
def lp_teach(request):
    from core.logic import lp_course as C
    from core.models import LtAttempt, LtLesson
    rows = C.progress_table()
    done = {(r["lang"], r["level"]): r["n"] for r in
            LtLesson.objects.filter(done_at__isnull=False).values("lang", "level").annotate(n=Count("id"))}
    learners = {(r["lang"], r["level"]): r["n"] for r in
                LtLesson.objects.values("lang", "level").annotate(n=Count("user", distinct=True))}
    passed = {(r["lang"], r["level"]): r["n"] for r in
              LtAttempt.objects.filter(kind="unit", passed=True, counted=True)
              .values("lang", "level").annotate(n=Count("id"))}
    for r in rows:
        k = (r["lang"], r["level"])
        r["learners"] = learners.get(k, 0)
        r["lessons_done"] = done.get(k, 0)
        r["tests_passed"] = passed.get(k, 0)
        r["lang_name"] = (r.get("name") or {}).get("bn" if request.GET.get("lang") != "en" else "en") or r["lang"]
    shown = [r for r in rows if r["units"] or r["live"]]
    S.audit(request, request.owner, "lpteach.view", target="progress")
    return page(request, "owner/lp_teach.html", {"rows": shown, "planned": len(rows) - len(shown)}, nav="lpteach")

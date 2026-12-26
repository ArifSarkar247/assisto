"""Teaching engine HTTP API (flag ``language_packs``; contract in
owner_actions/LANGUAGE_PARTNER_API.md §11). Every learner reads and writes
only their own rows (``request.user``); nothing here takes a user id."""
from rest_framework.response import Response

from . import lp_teach as T
from .lp_views import _LpView

R = Response


def _run(fn, *a, **kw):
    try:
        return R(fn(*a, **kw))
    except T.TeachError as e:
        return R(dict({"ok": False, "reason": e.reason}, **e.extra), status=e.status)


def _data(request):
    return request.data if isinstance(request.data, dict) else {}


class LtCatalogView(_LpView):
    def get(self, request):
        return self.handle(_run, T.catalog, request.user)


class LtPathView(_LpView):
    def get(self, request, lang, level):
        return self.handle(_run, T.path, request.user, lang[:8], level[:8])


class LtLessonView(_LpView):
    def get(self, request, lesson_id):
        return self.handle(_run, T.lesson, request.user, lesson_id[:48])


class LtCardView(_LpView):
    def post(self, request):
        d = _data(request)
        return self.handle(_run, T.card, request.user, str(d.get("lesson_id") or "")[:48],
                           str(d.get("item_id") or "")[:48], str(d.get("mode") or "")[:10], d.get("value"))


class LtExerciseView(_LpView):
    def post(self, request):
        d = _data(request)
        return self.handle(_run, T.exercise, request.user, str(d.get("lesson_id") or "")[:48],
                           str(d.get("ex_id") or "")[:48], d.get("answer"))


class LtRetryView(_LpView):
    def post(self, request):
        d = _data(request)
        return self.handle(_run, T.retry_exercises, request.user, str(d.get("lesson_id") or "")[:48])


class LtTaskView(_LpView):
    def post(self, request):
        d = _data(request)
        return self.handle(_run, T.task, request.user, str(d.get("lesson_id") or "")[:48], d.get("text"))


class LtTaskAiView(_LpView):
    def post(self, request):
        d = _data(request)
        return self.handle(_run, T.task_ai, request.user, str(d.get("lesson_id") or "")[:48], d.get("text"),
                           d.get("seconds"))


class LtReviewView(_LpView):
    def get(self, request, lang):
        try:
            n = int(request.query_params.get("n") or T.REVIEW_BATCH)
        except ValueError:
            n = T.REVIEW_BATCH
        return self.handle(_run, T.review, request.user, lang[:8], n)


class LtMistakesView(_LpView):
    def get(self, request, lang):
        return self.handle(_run, T.mistakes, request.user, lang[:8])


class LtSummaryView(_LpView):
    def get(self, request, lang):
        return self.handle(_run, T.summary, request.user, lang[:8])


class LtGoalView(_LpView):
    def post(self, request, lang):
        return self.handle(_run, T.set_goal, request.user, lang[:8], _data(request).get("goal"))


class LtTestStartView(_LpView):
    def post(self, request, unit_id):
        return self.handle(_run, T.test_start, request.user, unit_id[:48])


class LtTestSubmitView(_LpView):
    def post(self, request, pk):
        return self.handle(_run, T.test_submit, request.user, pk, _data(request).get("answers"))


class LtExamView(_LpView):
    def get(self, request, exam_id):
        return self.handle(_run, T.exam_state, request.user, exam_id[:48])


class LtExamStartView(_LpView):
    def post(self, request, exam_id):
        return self.handle(_run, T.exam_start, request.user, exam_id[:48],
                           str(_data(request).get("module") or "")[:16])


class LtExamSubmitView(_LpView):
    def post(self, request, pk):
        return self.handle(_run, T.exam_submit, request.user, pk, _data(request).get("answers"))

"""sales-setup — REMAINING_WORK new-2 (mockup 81). Logic: core/bizai_setup.py.
Switch: sales_setup_interview (off until the owner's yes on mockup 81).
Owner only (staff cannot change the shop's policies).

  GET  bizai/setup               where the interview stands + the next question
  POST bizai/setup/preview       {key, text} -> what would be saved (nothing saved)
  POST bizai/setup/save          {key, text} -> saved + the next question
"""
from rest_framework.response import Response
from rest_framework.views import APIView

from . import bizai_setup as ST
from . import feature_flags as FF
from .business_views import _owner_only, _require_business
from .i18n import is_play_flavour, pick, req_lang

FLAG = "sales_setup_interview"


class _Base(APIView):
    def shop(self, request):
        lang = req_lang(request)
        if not FF.is_on(FLAG, request.user, is_play_flavour(request)):
            return None, Response({"ok": False, "reason": "off",
                                   "detail": pick(lang, "এই সুবিধা এখন বন্ধ।", "This feature is off right now.")},
                                  status=404)
        prof, role, bad = _require_business(request)
        if bad:
            return None, bad
        no = _owner_only(request, role)
        if no is not None:
            return None, no
        return prof, None

    @staticmethod
    def refuse(request, reason):
        return Response({"ok": False, "reason": reason, "detail": ST.message(reason, req_lang(request))},
                        status=400)


class SetupStateView(_Base):
    def get(self, request):
        prof, bad = self.shop(request)
        if bad:
            return bad
        return Response(ST.state(prof, req_lang(request)))


class SetupPreviewView(_Base):
    def post(self, request):
        prof, bad = self.shop(request)
        if bad:
            return bad
        d = request.data or {}
        key = str(d.get("key") or "")
        value, err = ST.parse(key, d.get("text"))
        if err:
            return self.refuse(request, err)
        return Response({"ok": True, "key": key, "skip": bool(value.get("skip")),
                         "preview": ST.preview_text(key, value, req_lang(request))})


class SetupSaveView(_Base):
    def post(self, request):
        prof, bad = self.shop(request)
        if bad:
            return bad
        d = request.data or {}
        st, line, err = ST.save(prof, request.user, str(d.get("key") or ""), d.get("text"),
                                req_lang(request))
        if err:
            return self.refuse(request, err)
        return Response({"ok": True, "saved": line, "state": st})

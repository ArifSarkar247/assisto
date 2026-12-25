"""vision-3: POST /contract/ai — the contract analyzer's real AI read
(core.contract_ai). Flag `contract_analyzer`.

    JSON      {text, lang?, continue_after?, dry_run?, expected_credits?}
    multipart file=<PDF> (+ lang, dry_run, expected_credits, continue_after) —
              the PDF's text layer (no OCR)
    GET       the price table + what is supported (pdf yes, photo OCR later)

200 with an honest `ai_state` (used | cut | quote | no_key | busy | cap |
bad_reply | empty_text | too_short | too_many_pages | pdf_*), except:
402 `credits` (the balance cannot pay the price — told before any AI call),
409 `price_changed` (the price is now above `expected_credits`, the price the
app showed; nothing charged), 403 when the feature is off and 400 for a body
that is not text. Nothing is stored and nothing is logged: the contract text
never leaves this request."""
from rest_framework.response import Response
from rest_framework.views import APIView

from . import contract_ai as C
from .i18n import is_play_flavour, pick, req_lang

FLAG = "contract_analyzer"


def _flag(request):
    try:
        from . import feature_flags as FF
        return bool(FF.is_on(FLAG, request.user, is_play_flavour(request)))
    except Exception:  # noqa: BLE001
        return False


def _off(request):
    return Response({"error": "feature_off",
                     "detail": pick(req_lang(request), "এই ফিচারটি এখনো চালু হয়নি।",
                                    "This feature is not available yet.")}, status=403)


# the states that are not a 200 (same codes as meetings / CV / call notes)
STATUS = {"credits": 402, "price_changed": 409}


def _out(body):
    status = STATUS.get(body.get("ai_state"), 200)
    if status != 200:
        body.setdefault("reason", body["ai_state"])   # the app's shared 402 handling
    return Response(body, status=status)


def _expected(data):
    """The price the app showed (int), None when not sent (an older app);
    a broken value never lets a higher price through (-1 -> 409)."""
    v = data.get("expected_credits")
    if v is None or v == "":
        return None
    try:
        return int(v)
    except (TypeError, ValueError):
        return -1


def _pdf_available():
    try:
        import pypdf  # noqa: F401
        return True
    except ImportError:
        return False


class ContractAIView(APIView):
    def get(self, request):
        if not _flag(request):
            return _off(request)
        lang = req_lang(request)
        return Response({"per_page": C.CREDITS_PER_PAGE, "min_credits": C.MIN_CREDITS,
                         "chars_per_page": C.CHARS_PER_PAGE, "max_pages": C.MAX_PAGES,
                         "pdf": _pdf_available(), "ocr": False,
                         "ocr_note": C.OCR_LATER["en" if lang == "en" else "bn"],
                         "legal_notice": C.NOTICE["en" if lang == "en" else "bn"]})

    def post(self, request):
        if not _flag(request):
            return _off(request)
        data = request.data or {}
        asked = str(data.get("lang") or "").strip().lower()
        dry = str(data.get("dry_run") or "").lower() in ("1", "true", "yes")
        up = request.FILES.get("file")
        if up is not None:
            lang = C.reply_lang("", asked, req_lang(request))
            raw = up.read(C.MAX_PDF_BYTES + 1)
            try:
                text, pages = C.pdf_text(raw)
            except C.ContractAIError as e:
                kw = {"max": C.MAX_PAGES} if e.code == "too_many_pages" else {}
                return Response({"ai_state": e.code, "source": "pdf", "charged": 0,
                                 "ocr": False, "ocr_note": C.OCR_LATER[lang],
                                 "legal_notice": C.NOTICE[lang],
                                 "message": C.message(e.code, lang, **kw)})
            lang = C.reply_lang(text, asked, req_lang(request))
            cont = data.get("continue_after") or ""
            if not isinstance(cont, str):
                return Response({"error": "bad_continue"}, status=400)
            return _out(C.analyze(request.user, text, pages, lang, source="pdf",
                                  cont=cont[:C.MAX_REPLY_CHARS * 2], dry_run=dry,
                                  expected=_expected(data)))
        text = data.get("text")
        if text is not None and not isinstance(text, str):
            return Response({"error": "bad_text"}, status=400)
        cont = data.get("continue_after") or ""
        if not isinstance(cont, str):
            return Response({"error": "bad_continue"}, status=400)
        text = text or ""
        lang = C.reply_lang(text, asked, req_lang(request))
        return _out(C.analyze(request.user, text, C.text_pages(text), lang,
                              source="text", cont=cont[:C.MAX_REPLY_CHARS * 2], dry_run=dry,
                              expected=_expected(data)))

from django.contrib import admin
from django.urls import path, include

from core import views_halaladz as _hzv  # halaladz
from core import views_share as _shv  # share

urlpatterns = [
    path("admin/", admin.site.urls),
    # halaladz: HalalAdz -> Assisto webhook at EXACTLY this path (the order
    # names it); every other API lives under /api/v1/. HMAC-signed, no token.
    path("api/integrations/halaladz/notify", _hzv.HalalAdzNotifyView.as_view()),
    # share: Assisto Share -> Assisto webhooks, one URL + secret per channel
    # (vip | public | admin). HMAC-signed, no token, raw body (core/share.py).
    path("api/integrations/share/<str:channel>", _shv.share_webhook),
    # sharehook: the single URL for all three channels (QUESTIONS A1); before
    # the api/v1/ include so no token auth / CSRF ever applies to it.
    path("api/v1/share/webhook", _shv.share_webhook_single),
    path("api/v1/", include("core.urls")),
    path("api/v1/crm/", include("crm.urls")),  # app uses /api/v1 prefix (fix: was only /api/crm/)
    path("api/crm/", include("crm.urls")),
    path("crm/", include("crm.weburls")),
    path("", include("web.urls")),
]

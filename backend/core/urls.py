from django.urls import path
from rest_framework.routers import DefaultRouter

from . import views
from . import views_legacy as vlegacy  # legacy-inactivity

from . import views_tracker_wizard as trackwiz  # tracker-wizard
from . import media_sign
from . import views_aileft_catalog as aileft_cat   # aileft
from . import invoice_views as invv   # invoices
from . import views_module5 as m5
from . import views_build61 as b61
from . import views_gap_circle as gapc  # noqa: E402  gap-circle
from . import views_sjduring as sjd  # sjduring
from . import views_maps as vmaps   # mapscost
from . import views_guardian as vg
from . import views_m2 as m2
from . import views_p3_circle as p3c
from . import business_views as bz
from . import ledger_views as lgv
from . import ledger_entry_views as lev  # acctui
from . import account_mode as acctmode   # acctmode
from . import ledger2_views as l2v  # ledger2
from . import views_tagada2 as tg2   # tagada2
from . import khata_duelink   # qbiz
from . import views_messenger as msg
from . import views_security as secv
from . import views_registry as reg
from . import views_lost as lost
from . import views_account_deletion as acctdel
from . import views_chat as chatv
from . import shop_views as shop
from . import views_push as pushv
from . import views_family100 as fam100
from . import views_famcare as famc  # famcare
from . import views_family_brain as fcb  # fcbrain
from . import views_family_v3 as f3  # fcscreen
from . import views_moneybar  # moneybar
from . import views_contract_ai  # vision-3
from . import views_ads as ads_views
from . import vault_recovery as vaultrec  # vault100
from . import vault_e2e as vaulte2e  # p3docs
from . import views_voice as voicev
from . import views_nearby as nearbyv  # nearby
from . import views_city as cityv  # citydata
from . import views_fcsos as fcsosv  # fcsos

router = DefaultRouter()
router.register("memory", views.MemoryViewSet, basename="memory")
router.register("reminders", views.ReminderViewSet, basename="reminder")
router.register("notes", views.NoteViewSet, basename="note")
router.register("todos", views.TodoViewSet, basename="todo")
router.register("support", views.SupportViewSet, basename="support")
router.register("documents", views.DocumentViewSet, basename="document")
router.register("accounts", views.AccountViewSet, basename="account")
router.register("transactions", views.TransactionViewSet, basename="transaction")
router.register("budgets", views.BudgetViewSet, basename="budget")
router.register("loans", views.LoanViewSet, basename="loan")
router.register("goals", views.SavingsGoalViewSet, basename="goal")
router.register("subscriptions", views.SubscriptionViewSet, basename="subscription")
router.register("family", views.FamilyMemberViewSet, basename="family")
router.register("medicines", views.MedicineViewSet, basename="medicine")
router.register("doctors", views.DoctorViewSet, basename="doctor")
router.register("prescriptions", views.PrescriptionViewSet, basename="prescription")
router.register("school", views.SchoolItemViewSet, basename="school")
router.register("watchers", views.WatcherViewSet, basename="watcher")
router.register("contacts", views.ContactViewSet, basename="contact")
router.register("meetings", views.MeetingViewSet, basename="meeting")
# PA Secretary Mode (§14) collections
router.register("pa/visitors", views.PaVisitorsViewSet, basename="pa-visitors")
router.register("pa/followups", views.PaFollowupsViewSet, basename="pa-followups")
router.register("pa_schedule", views.PaScheduleViewSet, basename="pa-schedule")
# Wave E generic collections (task manager #21 + Section-20 money modules)
for _name, _vs in views.GENERIC_COLLECTION_VIEWSETS.items():
    router.register(_name, _vs, basename="gencol-" + _name.replace("/", "-"))
router.register("autopay", views.AutoPayRuleViewSet, basename="autopay")
router.register("products", views.ProductViewSet, basename="product")
router.register("orders", views.OrderViewSet, basename="order")
router.register("nominees", views.NomineeViewSet, basename="nominee")
router.register("jobs", views.JobViewSet, basename="job")
# Payment / auto-pay LADDER (SPEC v2.1 §21) — one table, two kind-filtered tabs.
router.register("ladder-receivable", views.LadderReceivableViewSet,
                basename="ladder-receivable")
router.register("ladder-payable", views.LadderPayableViewSet,
                basename="ladder-payable")

urlpatterns = [
    path("health", views.health),
    path("m/<path:name>", media_sign.serve_signed),
    path("version", views.version),
    path("app/latest", views.app_latest),
    path("ai/status", views.ai_status),

    path("auth/register", views.RegisterView.as_view()),
    path("auth/login", views.LoginView.as_view()),
    path("auth/logout", views.LogoutView.as_view()),
    path("auth/otp/request", views.OTPRequestView.as_view()),

    path("me", views.MeView.as_view()),
    path("me/avatar", views.MeAvatarView.as_view()),
    path("audit", views.AuditListView.as_view()),
    path("undo", views.UndoView.as_view()),
    # Action Center (SPEC v2.1 §21, feature #9) — pending-approval queue + log.
    path("actions/pending", views.PendingActionsView.as_view()),
    path("actions/<int:pk>/approve", views.PendingActionApproveView.as_view()),
    path("actions/<int:pk>/reject", views.PendingActionRejectView.as_view()),
    path("actions/log", views.ActionLogView.as_view()),
    path("sources", views.SourcePermissionView.as_view()),
    path("documents/<int:pk>/file", views.DocumentFileView.as_view()),
    # vault-phone-first (owner 017): the phone holds a verified copy -> the
    # old server copy goes, only with the user's own confirm
    path("documents/<int:pk>/moved", views.DocumentMovedView.as_view()),
    # vault100: forgotten-PIN recovery (verification only; the PIN stays on the phone)
    path("vault/recovery/status", vaultrec.VaultRecoveryStatusView.as_view()),
    path("vault/recovery/verify", vaultrec.VaultRecoveryVerifyView.as_view()),
    # p3docs: end-to-end key wraps, trusted-person recovery, share links
    path("vault/e2e/state", vaulte2e.VaultE2EStateView.as_view()),
    path("vault/e2e/recovery", vaulte2e.VaultRecoveryWrapView.as_view()),
    path("vault/e2e/backup-key", vaulte2e.VaultBackupKeyView.as_view()),  # phone-first
    path("vault/e2e/helpers", vaulte2e.VaultHelperView.as_view()),
    path("vault/e2e/helpers/<int:pk>", vaulte2e.VaultHelperDeleteView.as_view()),
    path("vault/e2e/help/request", vaulte2e.VaultHelpRequestView.as_view()),
    path("vault/e2e/help/cancel", vaulte2e.VaultHelpCancelView.as_view()),
    path("vault/e2e/help/inbox", vaulte2e.VaultHelpInboxView.as_view()),
    path("vault/e2e/help/<int:pk>/<str:action>", vaulte2e.VaultHelpDecideView.as_view()),
    path("vault/share", vaulte2e.VaultShareView.as_view()),
    path("vault/share/<int:pk>/revoke", vaulte2e.VaultShareRevokeView.as_view()),
    path("emergency", views.EmergencyCardView.as_view()),
    path("account-mode", acctmode.AccountModeView.as_view()),  # acctmode
    path("money/summary", views.MoneySummaryView.as_view()),
    path("money/trends", views.MoneyTrendsView.as_view()),
    path("money/networth", views.MoneyNetWorthView.as_view()),
    path("money/wrapped", views.MoneyWrappedView.as_view()),
    # Advanced Budget module (feature #50). Specific sub-paths first so the bare
    # create/goal-link POST path doesn't swallow them.
    path("money/budget/month", views.MoneyBudgetView.as_view(), {"action": "month"}),
    path("money/budget/history", views.MoneyBudgetView.as_view(), {"action": "history"}),
    path("money/budget/plan", views.MoneyBudgetView.as_view(), {"action": "plan"}),
    path("money/budget/template", views.MoneyBudgetView.as_view(), {"action": "template"}),
    path("money/budget/goal-link", views.MoneyBudgetView.as_view(), {"action": "goal-link"}),
    path("money/budget/<int:pk>/delete", views.MoneyBudgetView.as_view(), {"action": "delete"}),
    path("money/budget/<int:pk>", views.MoneyBudgetView.as_view()),
    path("money/budget", views.MoneyBudgetView.as_view()),
    path("money/budget-detail", views.MoneyBudgetDetailView.as_view()),
    path("money/report", views.MoneyReportView.as_view()),
    path("money/report.pdf", views.MoneyReportExportView.as_view(), {"fmt": "pdf"}),
    path("money/report.xlsx", views.MoneyReportExportView.as_view(), {"fmt": "xlsx"}),
    path("money/parse", views.MoneyParseView.as_view()),
    path("money/learn-category", views.MoneyLearnCategoryView.as_view()),
    path("medicines/<int:pk>/taken", views.MedicineTakenView.as_view()),
    path("medicines/<int:pk>/escalation", views.MedicineEscalationView.as_view()),
    path("medicines/today", views.MedicineTodayView.as_view()),
    path("medicines/history", views.MedicineHistoryView.as_view()),
    path("medicines/caregiver", views.CaregiverDashboardView.as_view()),
    path("medicines/doctor-pdf", views.DoctorVisitPdfView.as_view()),
    path("scam/check", views.ScamCheckView.as_view()),
    path("scam/library", views.ScamLibraryView.as_view()),
    path("scam/report", views.ScamReportView.as_view()),
    path("safety/checkin", views.SafetyCheckinView.as_view()),
    path("safety/checkin/arrived", views.SafetyCheckinArrivedView.as_view()),
    path("reminders/parse", views.ReminderParseView.as_view()),
    path("memory/search", views.MemorySearchView.as_view()),
    path("plans", views.PlansPublicView.as_view()),
    path("briefing", views.briefing),
    path("alerts", views.alerts),

    # ---- push (FCM HTTP v1, key-gated) ----
    path("devices/register", pushv.DeviceRegisterView.as_view()),
    path("devices/unregister", pushv.DeviceUnregisterView.as_view()),
    path("push/status", pushv.PushStatusView.as_view()),

    # ---- home notification centre + dynamic suggestions ----
    path("notif/reminders", views.notif_reminders),
    path("notif/reminders/<str:item_id>/snooze", views.notif_reminder_snooze),
    path("notif/feed", views.notif_feed),
    path("notif/read-all", views.notif_read_all),
    path("notif/<str:item_id>/seen", views.notif_seen),
    path("home/suggestions", views.home_suggestions),
    path("home/suggestions/dismiss", views.home_suggestions_dismiss),
    path("home/suggestions/tap", views.home_suggestions_tap),
    path("home/badges", views.home_badges),

    path("scan", views.LifeScanView.as_view()),
    path("agent", views.AgentView.as_view()),
    path("agent/stream", views.AgentStreamView.as_view()),         # aileft: home chat streaming
    path("chat/stop", chatv.ChatStopView.as_view()),                # aileft: Stop = pay only what was shown
    path("agent/confirm", chatv.AgentConfirmView.as_view()),        # AI rebuild 01:02
    path("agent/ai-entries", chatv.AgentEntriesView.as_view()),     # AI rebuild 01:02

    # AI Chat (Part 3) — ChatGPT-like multi-turn chat with history.
    path("chat/sessions", chatv.ChatSessionsView.as_view()),
    path("chat/sessions/<int:sid>", chatv.ChatSessionDetailView.as_view()),
    path("chat/sessions/<int:sid>/messages", chatv.ChatMessagesView.as_view()),
    path("chat/sessions/<int:sid>/send", chatv.ChatSendView.as_view()),
    path("chat/sessions/<int:sid>/stream", chatv.ChatStreamView.as_view()),
    path("chat/sessions/<int:sid>/regenerate", chatv.ChatRegenerateView.as_view()),
    path("chat/report", chatv.AiReportView.as_view()),  # ai-report
    path("chat/status", chatv.ChatStatusView.as_view()),  # aivoice
    path("chat/levels", chatv.ChatLevelsView.as_view()),  # aifinal PART 3
    path("chat/welcome-credits", chatv.ChatWelcomeCreditsView.as_view()),  # aifinal PART 4
    path("wrapped", views.wrapped),
    path("invite", views.InviteView.as_view()),
    path("export", views.ExportView.as_view()),
    path("export/excel", views.ExportExcelView.as_view()),
    path("export/pdf", views.ExportPdfView.as_view()),
    path("account", views.DeleteAccountView.as_view()),
    # Secure "Delete my profile & all data" — Play-compliant 7-day grace,
    # gated like Section 8 (password + OTP + Security PIN, theft-blocked, delayed).
    path("account/delete/preview", acctdel.AccountDeletePreviewView.as_view()),
    path("account/delete/request", acctdel.AccountDeleteRequestView.as_view()),
    path("account/delete/cancel", acctdel.AccountDeleteCancelView.as_view()),
    path("account/delete/status", acctdel.AccountDeleteStatusView.as_view()),
    path("account/delete/start-fresh", acctdel.AccountStartFreshView.as_view()),  # dl1

    # Integrations admin (owner-only)
    path("admin/integrations", views.IntegrationsListView.as_view()),
    path("admin/integrations/<slug:slug>", views.IntegrationSaveView.as_view()),
    path("admin/integrations/<slug:slug>/test", views.IntegrationTestView.as_view()),

    # Monetization (P3)
    path("me/plan", views.PlanView.as_view()),
    path("credits/rewarded", views.RewardedAdView.as_view()),
    # Business Model Build 2 — credit packs + ad wallet
    path("credits/packs", b61.CreditPacksView.as_view()),
    path("credits/history", b61.CreditHistoryView.as_view()),
    path("credits/topup", b61.CreditTopupView.as_view()),
    path("credits/topup/confirm", b61.CreditTopupConfirmView.as_view()),
    path("ads/event", b61.AdEventView.as_view()),
    path("ads/wallet", b61.AdWalletView.as_view()),
    # Business Model Build 3 — storage meter + usage summary
    path("storage/meter", b61.StorageMeterView.as_view()),
    path("me/usage-summary", b61.UsageSummaryView.as_view()),
    path("waitlist", views.WaitlistView.as_view()),
    path("watch/feed", views.watch_feed),
    path("nearby", views.nearby),
    path("nearby/area", nearbyv.nearby_area),            # nearby
    path("nearby/report", nearbyv.nearby_report),        # nearby
    path("nearby/sponsored", nearbyv.nearby_sponsored),  # nearby
    # citydata: City Service (owner_actions/CITY_SERVICE_API.md)
    path("city/where", cityv.city_where),
    path("city/plan", cityv.city_plan),
    path("city/package", cityv.city_package),
    path("city/stations", cityv.city_stations),
    path("city/station/<str:stop_id>", cityv.city_station),
    path("city/metro", cityv.city_metro),
    path("city/route/<str:route_id>", cityv.city_route),
    path("city/search", cityv.city_search),
    path("city/stops/near", cityv.city_stops_near),
    path("city/terminals", cityv.city_terminals),
    path("city/ghats", cityv.city_ghats),
    path("city/offices", cityv.city_offices),
    path("city/reports", cityv.city_reports),
    path("city/reports/<int:rid>/flag", cityv.city_report_flag),
    path("city/correction", cityv.city_correction),
    path("city/fare-report", cityv.city_fare_report),
    path("city/night-rating", cityv.city_night_rating),
    path("city/trips/consent", cityv.city_trip_consent),
    path("city/trips", cityv.city_trip),
    path("city/trips/confirm", cityv.city_trip_confirm_ride),  # mapapp (renamed: citycov owns city_trip_confirm(tid))
    path("city/trips/mine", cityv.city_trip_mine),  # mapapp
    path("city/map", cityv.city_map),  # mapapp
    path("city/women", cityv.city_women),
    path("city/field-stops", cityv.city_field_stops),  # citycov
    path("city/trips/<int:tid>/confirm", cityv.city_trip_confirm),  # citycov
    path("artist/favourite", views.FavouriteArtistView.as_view()),
    path("finance", views.FinanceView.as_view()),
    path("prices/official", views_moneybar.OfficialPricesView.as_view()),  # moneybar
    path("contract/ai", views_contract_ai.ContractAIView.as_view()),  # vision-3
    path("guides", views.govt_guide),
    path("me/elderly", views.ElderlyModeView.as_view()),
    path("autopay/stop-all", views.autopay_stop_all),
    path("ladder/stop-all", views.ladder_stop_all),
    path("studio", views.AgentStudioView.as_view()),
    path("inbox", views.InboxView.as_view()),
    path("business/reply", views.BusinessReplyView.as_view()),
    path("business/order", views.BusinessOrderCaptureView.as_view()),
    path("webhook/whatsapp", views.WhatsAppWebhookView.as_view()),

    # ===== Business v2 (Phase B) — khata + selling + AI assistant =====
    # BUSINESS PROFILES (§1) — list / create / select
    path("business/profiles", bz.ProfilesView.as_view()),
    path("business/profiles/select", bz.ProfileSelectView.as_view()),

    # SELLING (§3) — catalog, quick-sell cart, checkout, customers, reports
    path("business/products/photo", aileft_cat.CatalogPhotoView.as_view()),  # aileft
    path("business/products", bz.ProductsView.as_view()),
    path("business/products/<int:pk>", bz.ProductDetailView.as_view()),
    path("business/products/import", bz.ProductImportView.as_view()),
    path("business/products/<int:pk>/variants", bz.ProductVariantView.as_view()),
    path("business/cart/add", bz.CartAddView.as_view()),
    path("business/cart/line/<int:line_id>/price", bz.CartSetPriceView.as_view()),
    path("business/cart/line/<int:line_id>/qty", bz.CartSetQtyView.as_view()),
    path("business/cart/line/<int:line_id>", bz.CartRemoveView.as_view()),
    path("business/cart/line/<int:line_id>/remove", bz.CartRemovePostView.as_view()),
    path("business/cart/discount/preview", bz.CartDiscountPreviewView.as_view()),
    path("business/sales/checkout", bz.CheckoutView.as_view()),
    path("business/sales/<int:pk>/receipt", bz.ReceiptView.as_view()),
    path("business/sales/<int:pk>/receipt.pdf", bz.ReceiptPdfView.as_view()),
    # invoices — 58/80 mm + A4 invoice data, VAT, manual service invoices
    path("business/sales/<int:pk>/invoice", invv.SaleInvoiceView.as_view()),
    path("business/sales/<int:pk>/invoice/details", invv.SaleInvoiceDetailsView.as_view()),
    path("business/invoice/settings", invv.InvoiceSettingsView.as_view()),
    path("business/invoices/sales", invv.InvoiceSalesView.as_view()),
    path("business/invoices", invv.ManualInvoicesView.as_view()),
    path("business/invoices/<int:pk>", invv.ManualInvoiceDetailView.as_view()),
    path("business/invoices/<int:pk>/cancel", invv.ManualInvoiceCancelView.as_view()),
    path("business/customers", bz.CustomersView.as_view()),
    path("business/customers/dedupe", bz.CustomerDedupeView.as_view()),
    path("business/customers/<str:phone>/history", bz.CustomerHistoryView.as_view()),
    path("business/reports", bz.ReportsView.as_view()),
    path("business/reports/bank-loan", bz.BankLoanReportView.as_view()),

    # KHATA + CASHBOX
    path("business/khata/parties", bz.KhataPartiesView.as_view()),
    path("business/khata/parties/<int:pk>/statement", bz.KhataStatementView.as_view()),
    path("business/khata/parties/<int:pk>/statement.pdf", bz.KhataStatementPdfView.as_view()),
    path("business/khata/parties/<int:pk>/entries", bz.KhataEntryView.as_view()),
    path("business/khata/parties/<int:pk>/payment", bz.KhataPaymentView.as_view()),
    path("business/khata/net-position", bz.KhataNetPositionView.as_view()),
    # ledger (flag accounting_v2): double-entry books
    path("business/books/sync", lgv.BooksSyncView.as_view()),
    path("business/books/accounts", lgv.BooksAccountsView.as_view()),
    path("business/books/journal", lgv.BooksJournalView.as_view()),
    path("business/books/trial-balance", lgv.BooksTrialBalanceView.as_view()),
    path("business/books/profit-loss", lgv.BooksProfitLossView.as_view()),
    path("business/books/balance-sheet", lgv.BooksBalanceSheetView.as_view()),
    path("business/books/lock", lgv.BooksLockView.as_view()),
    path("business/books/journal/<int:pk>/reverse", lgv.BooksReverseView.as_view()),
    path("business/books/opening", lgv.BooksOpeningView.as_view()),
    path("business/books/expense", lgv.BooksExpenseView.as_view()),
    path("business/books/cash-flow", lgv.BooksCashFlowView.as_view()),
    path("business/books/vat", lgv.BooksVatView.as_view()),
    # acctui: simple entry / opening hints / VAT detail / audit / close (ledger_entry_views)
    path("business/acct/entries", lev.AcctEntriesView.as_view()),
    path("business/acct/entries/<str:client_id>/void", lev.AcctVoidView.as_view()),
    path("business/acct/hints", lev.AcctHintsView.as_view()),
    path("business/acct/vat", lev.AcctVatView.as_view()),
    path("business/acct/audit", lev.AcctAuditView.as_view()),
    path("business/acct/export-log", lev.AcctExportLogView.as_view()),
    path("business/acct/lock", lev.AcctLockView.as_view()),
    # ledger2: cashbox reclass / per-product VAT / year close / cost-0 sales
    path("business/acct/cashbox", l2v.AcctCashboxView.as_view()),
    path("business/acct/cashbox/<int:pk>/classify", l2v.AcctCashboxClassifyView.as_view()),
    path("business/acct/vat-rates", l2v.AcctVatRatesView.as_view()),
    path("business/acct/year-close", l2v.AcctYearCloseView.as_view()),
    path("business/acct/year-reopen", l2v.AcctYearReopenView.as_view()),
    path("business/acct/cost-gaps", l2v.AcctCostGapsView.as_view()),
    path("business/acct/cost-gaps/apply", l2v.AcctCostApplyView.as_view()),
    path("business/khata/export", bz.KhataExportView.as_view()),   # bizbar
    path("business/staff", bz.StaffView.as_view()),   # bizbar
    path("business/staff/<int:pk>/remove", bz.StaffRemoveView.as_view()),   # bizbar
    path("business/khata/tagada/single/<int:pk>", bz.TagadaSingleView.as_view()),
    path("business/khata/tagada/bulk", bz.TagadaBulkView.as_view()),
    path("business/khata/tagada/sms/<int:pk>", bz.TagadaSmsSendView.as_view()),   # smsotp
    path("business/khata/tagada/schedule", bz.TagadaScheduleView.as_view()),
    path("business/khata/tagada/schedule/<int:pk>", bz.TagadaScheduleDetailView.as_view()),   # ledger100
    path("business/khata/entries/<int:pk>", bz.KhataEntryEditView.as_view()),   # ledger100
    # tagada2: send order + shop <-> customer chat + invite + SMS parts + My Dues
    path("business/khata/tagada/send/<int:pk>", tg2.TagadaSendView.as_view()),
    path("business/khata/parties/<int:pk>/chat", tg2.KhataChatView.as_view()),
    path("business/khata/parties/<int:pk>/invite", tg2.KhataInviteView.as_view()),
    path("business/khata/parties/<int:pk>/due-link", khata_duelink.KhataDueLinkView.as_view()),   # qbiz
    path("business/sms/balance", tg2.SmsBalanceView.as_view()),
    path("me/dues", tg2.MyDuesView.as_view()),
    path("me/dues/<int:bid>", tg2.MyDuesShopView.as_view()),
    path("me/dues/<int:bid>/prefs", tg2.MyDuesPrefsView.as_view()),
    path("me/dues/<int:bid>/chat", tg2.MyDuesChatView.as_view()),
    path("business/cashbox/<str:day>", bz.CashboxView.as_view()),
    path("business/cashbox/<str:day>/opening", bz.CashboxOpeningView.as_view()),
    path("business/cashbox/<str:day>/entries", bz.CashboxEntryView.as_view()),
    path("business/cashbox/<str:day>/reconcile", bz.CashboxReconcileView.as_view()),

    # AI SALES ASSISTANT (§4) — PAID + key-gated
    path("business/ai/reply", bz.AiReplyView.as_view()),
    path("business/ai/bargain", bz.AiBargainView.as_view()),
    path("business/ai/disclose", bz.AiDiscloseView.as_view()),
    path("business/ai/morning-summary", bz.MorningSummaryView.as_view()),
    path("business/ai/voice-entry", bz.VoiceEntryView.as_view()),
    path("business/ai/paper-khata", bz.PaperKhataView.as_view()),
    path("business/ai/match-payment", bz.MatchPaymentView.as_view()),
    path("business/ai/insights", bz.InsightsView.as_view()),
    # AI chat inbox + channels (official platforms only; PAID + key-gated)
    path("business/ai/channels", bz.AiChannelsView.as_view()),
    path("business/ai/threads", bz.AiThreadsView.as_view()),
    path("business/ai/threads/<int:pk>", bz.AiThreadDetailView.as_view()),
    path("business/ai/threads/<int:pk>/send", bz.AiThreadSendView.as_view()),
    path("business/ai/threads/<int:pk>/takeover", bz.AiThreadTakeoverView.as_view()),
    # per-product bargaining ladders (PAID; min_price read-only floor)
    path("business/bargain/rules", bz.BargainRulesView.as_view()),
    path("business/bargain/rules/<int:pk>", bz.BargainRuleSaveView.as_view()),
    # shop policies (FREE; feeds AI context)
    path("business/policies", bz.PoliciesView.as_view()),
    # orders list + detail (FREE, scoped)
    path("business/orders", bz.OrdersListView.as_view()),
    path("business/orders/<int:pk>", bz.OrderDetailView.as_view()),
    path("business/orders/<int:pk>/advance", bz.OrderAdvanceView.as_view()),
    path("business/orders/<int:pk>/parcel", bz.OrderParcelView.as_view()),
    path("business/outbound/plan", bz.OutboundPlanView.as_view()),
    path("business/webhook/send", bz.WebhookSendView.as_view()),
    path("business/webhook/incoming", bz.WebhookIncomingView.as_view()),
    path("business/payments/qr", bz.MerchantQrView.as_view()),
    path("business/payments/link", bz.PaymentLinkView.as_view()),
    # #67 Selective sharing (SPEC v2.1 §21) — server-enforced per-member,
    # per-item consent. MUST precede router.urls so the literal `family/sharing*`
    # routes win over the FamilyMember router's `family/<pk>`. Trailing slashes
    # match the client's createItem/listItems path convention (api.dart _withSlash).
    # famcare (owner 28 Oct): pick from My Circle, limits (safety free = 5),
    # shared reminders, family shopping list, shared vault documents.
    # MUST precede router.urls (family/<pk>).
    # fcscreen: Family Care v3 (multi-family board, tasks, member page)
    path("family/v3/families", f3.FamiliesView.as_view()),
    path("family/v3/families/<int:fid>/board", f3.FamilyBoardView.as_view()),
    path("family/v3/families/<int:fid>/rename", f3.FamilyRenameView.as_view()),
    path("family/v3/families/<int:fid>/invite", f3.FamilyInviteView.as_view()),
    path("family/v3/families/<int:fid>/leave", f3.FamilyLeaveView.as_view()),
    path("family/v3/families/<int:fid>/remove/<int:uid>", f3.FamilyRemoveView.as_view()),
    path("family/v3/families/<int:fid>/members/<int:uid>", f3.FamilyMemberEditView.as_view()),
    path("family/v3/families/<int:fid>/tasks", f3.FamilyTasksView.as_view()),
    path("family/v3/invites/<int:mid>/<str:answer>", f3.InviteAnswerView.as_view()),
    path("family/v3/members/<int:uid>", f3.MemberPageView.as_view()),
    path("family/v3/tasks/<int:tid>/<str:action>", f3.FamilyTaskActionView.as_view()),
    path("family/limits", famc.FamilyLimitsView.as_view()),
    path("family/limits/", famc.FamilyLimitsView.as_view()),
    path("family/circle-pick", famc.FamilyCirclePickView.as_view()),
    path("family/circle-pick/", famc.FamilyCirclePickView.as_view()),
    path("family/from-circle", famc.FamilyFromCircleView.as_view()),
    path("family/from-circle/", famc.FamilyFromCircleView.as_view()),
    path("family/reminders", famc.FamilyTasksView.as_view()),
    path("family/reminders/", famc.FamilyTasksView.as_view()),
    path("family/reminders/<int:pk>/cancel", famc.FamilyTaskCancelView.as_view()),
    path("family/reminders/<int:pk>/cancel/", famc.FamilyTaskCancelView.as_view()),
    path("family/shopping", famc.FamilyShoppingView.as_view()),
    path("family/shopping/", famc.FamilyShoppingView.as_view()),
    path("family/shopping/clear-done", famc.FamilyShoppingClearView.as_view()),
    path("family/shopping/clear-done/", famc.FamilyShoppingClearView.as_view()),
    path("family/shopping/<int:pk>/toggle", famc.FamilyShoppingToggleView.as_view()),
    path("family/shopping/<int:pk>/toggle/", famc.FamilyShoppingToggleView.as_view()),
    path("family/shopping/<int:pk>/delete", famc.FamilyShoppingDeleteView.as_view()),
    path("family/shopping/<int:pk>/delete/", famc.FamilyShoppingDeleteView.as_view()),
    path("family/docs", famc.FamilyDocsView.as_view()),
    path("family/docs/", famc.FamilyDocsView.as_view()),
    path("family/docs/<int:pk>/revoke", famc.FamilyDocRevokeView.as_view()),
    path("family/docs/<int:pk>/revoke/", famc.FamilyDocRevokeView.as_view()),
    path("family/docs/<int:pk>/open", famc.FamilyDocOpenView.as_view()),
    path("family/docs/<int:pk>/open/", famc.FamilyDocOpenView.as_view()),
    path("family/docs/<int:pk>/file", famc.FamilyDocFileView.as_view()),
    path("family/docs/<int:pk>/file/", famc.FamilyDocFileView.as_view()),
    # family100: family alerts over server push (MUST precede router.urls).
    path("family/sos", fam100.FamilySosView.as_view()),
    path("family/sos/resolve", fam100.FamilySosResolveView.as_view()),
    path("family/sos/ladder", fam100.FamilySosLadderView.as_view()),  # sosat
    # fcsos: Family Care v3 SOS sender / receiver
    path("family/sos/location", fcsosv.SosLocationView.as_view()),
    path("family/sos/audio", fcsosv.SosAudioView.as_view()),
    path("family/sos/status", fcsosv.SosStatusView.as_view()),
    path("family/sos/settings", fcsosv.SosSettingsView.as_view()),
    path("family/sos/event/<int:pk>", fcsosv.SosEventView.as_view()),
    path("family/sos/event/<int:pk>/audio", fcsosv.SosEventAudioView.as_view()),
    path("family/fall/pending", fam100.FallPendingView.as_view()),   # sosat
    path("family/fall/ok", fam100.FallOkView.as_view()),             # sosat
    path("family/alerts", fam100.FamilyAlertsView.as_view()),
    # fcbrain (Family Care v3 BRAIN 2-7, MUST precede router.urls)
    path("family/brain/ping", fcb.BrainPingView.as_view()),
    path("family/brain/prefs", fcb.BrainPrefsView.as_view()),
    path("family/brain/pause", fcb.BrainPauseView.as_view()),
    path("family/brain/visibility", fcb.BrainVisibilityView.as_view()),
    path("family/brain/leave", fcb.BrainLeaveView.as_view()),
    path("family/brain/night-news", fcb.BrainNightNewsView.as_view()),
    path("family/brain/ask", fcb.BrainAskView.as_view()),
    path("family/brain/member/<int:uid>", fcb.BrainMemberView.as_view()),
    path("family/brain/watch", fcb.BrainWatchTokenView.as_view()),
    path("family/brain/watch-ping", fcb.BrainWatchPingView.as_view()),
    path("family/alerts/received", fam100.FamilyAlertReceivedView.as_view()),
    path("family/alerts/<int:pk>/seen", fam100.FamilyAlertSeenView.as_view()),
    path("family/sharing/consent/", views.FamilySharingConsentView.as_view()),
    path("family/sharing/consent", views.FamilySharingConsentView.as_view()),
    path("family/sharing/grant/", views.FamilySharingGrantView.as_view()),
    path("family/sharing/grant", views.FamilySharingGrantView.as_view()),
    path("family/sharing/revoke-member/",
         views.FamilySharingRevokeMemberView.as_view()),
    path("family/sharing/revoke-member",
         views.FamilySharingRevokeMemberView.as_view()),
    path("family/sharing/revoke-all/",
         views.FamilySharingRevokeAllView.as_view()),
    path("family/sharing/revoke-all", views.FamilySharingRevokeAllView.as_view()),
    path("family/sharing/audit/", views.FamilySharingAuditView.as_view()),
    path("family/sharing/audit", views.FamilySharingAuditView.as_view()),
    path("family/shared/<int:member_id>/<slug:item>/",
         views.FamilySharedItemView.as_view()),
    path("family/shared/<int:member_id>/<slug:item>",
         views.FamilySharedItemView.as_view()),

    # ===== CCTV / shop loss-prevention (Business, Part 4) =====
    # DEVICE ingest — per-shop ENROLLMENT TOKEN (not a user login). No video.
    path("shop/ingest", shop.ShopIngestView.as_view()),
    path("shop/hook/<str:vendor>/<str:camera_token>", shop.ShopCameraHookView.as_view()),
    path("shop/pos", shop.ShopPosIngestView.as_view()),
    # OWNER endpoints — normal Token auth + owner gate.
    path("shop/sites", shop.ShopSitesView.as_view()),
    path("shop/sites/<int:pk>", shop.ShopSiteDetailView.as_view()),
    path("shop/sites/<int:pk>/cameras", shop.ShopCamerasView.as_view()),
    path("shop/events", shop.ShopEventsView.as_view()),
    path("shop/events/<int:pk>/mark", shop.ShopEventMarkView.as_view()),
    path("shop/summary", shop.ShopSummaryView.as_view()),

    path("nominees/<int:pk>/activate", views.nominee_activate),
    path("nominees/<int:pk>/request-release", views.nominee_request_release),
    path("nominees/<int:pk>/confirm-open", views.nominee_confirm_open),
    path("nominees/<int:pk>/cancel-release", views.nominee_cancel_release),
    # legacy-inactivity (row 60): 404 while LEGACY_INACTIVITY_ENABLED is off
    path("legacy/rule", vlegacy.legacy_rule),
    path("legacy/im-here", vlegacy.legacy_im_here),
    path("legacy/grants/<int:grant_id>/revoke", vlegacy.legacy_revoke),
    path("legacy/trusted", vlegacy.legacy_trusted_list),
    path("legacy/trusted/<int:owner_id>", vlegacy.legacy_trusted_answer),
    path("legacy/shared", vlegacy.legacy_shared),
    path("legacy/shared/<int:grant_id>/<str:scope>", vlegacy.legacy_shared_view),
    path("jobs/<int:pk>/tailor", views.JobTailorView.as_view()),

    # ===== Module 5 (P13+) =====
    # Health
    path("health/tips", m5.HealthTipsView.as_view()),
    path("health/tips/emergency", m5.HealthEmergencyView.as_view()),
    path("medicine-db/search", m5.MedicineDbSearchView.as_view()),
    path("medicine-db/lookup", m5.MedicineDbLookupView.as_view()),
    path("birthdays", m5.BirthdaysView.as_view()),
    path("birthdays/drafts", m5.BirthdayDraftsView.as_view()),
    path("birthdays/<int:pk>/delete", m5.BirthdayDeleteView.as_view()),
    # Life
    path("appointments/", m5.AppointmentsView.as_view()),
    path("dictionary/lookup", m5.DictionaryLookupView.as_view()),
    path("ramadan/times", m5.RamadanTimesView.as_view()),
    path("ramadan/eid-card", m5.RamadanEidCardView.as_view()),
    path("ramadan/districts", m5.RamadanDistrictsView.as_view()),  # p3faith
    path("ramadan/month", m5.RamadanMonthView.as_view()),  # p3faith
    path("exam/watcher", m5.ExamWatcherView.as_view()),
    # Launch gaps
    path("auth/reset/request", m5.ResetRequestView.as_view()),
    path("auth/reset/confirm", m5.ResetConfirmView.as_view()),
    path("analytics/ingest", m5.AnalyticsIngestView.as_view()),
    path("analytics/dashboard", m5.AnalyticsDashboardView.as_view()),
    path("legal", m5.LegalIndexView.as_view()),
    path("legal/<slug:key>", m5.LegalPageView.as_view()),
    path("name/about", m5.NameAboutView.as_view()),
    path("photo/plan", m5.PhotoPlanView.as_view()),
    path("unseen", m5.UnseenView.as_view()),
    # Connected Circle
    path("circle/members", m5.CircleMembersView.as_view()),
    # #87 Chat organise (per-user pin/archive/mute/read)
    path("messenger/chats/<int:pk>/pin", m5.ChatPinView.as_view()),
    path("messenger/chats/<int:pk>/archive", m5.ChatArchiveView.as_view()),
    path("messenger/chats/<int:pk>/mute", m5.ChatMuteView.as_view()),
    path("messenger/chats/<int:pk>/read", m5.ChatReadView.as_view()),
    # #95/#96 message requests + message-level privacy
    path("circle/settings/message-privacy", m5.MessagePrivacyView.as_view()),
    path("circle/blocked", m5.CircleBlockedView.as_view()),
    path("circle/requests", m5.CircleRequestsView.as_view()),
    path("circle/keys", m5.CircleKeysView.as_view()),
    path("circle/request", m5.CircleRequestCreateView.as_view()),
    path("circle/request/<int:pk>/act", m5.CircleRequestActView.as_view()),
    path("circle/invite", m5.CircleInviteView.as_view()),
    path("circle/<int:pk>/sharing", m5.CircleSharingView.as_view()),
    path("circle/<int:pk>/report", m5.CircleReportView.as_view()),
    path("circle/<int:pk>/messages", m5.CircleMessagesView.as_view()),
    path("circle/<int:pk>/see/<slug:scope>", m5.CircleScopedReadView.as_view()),
    path("circle/messages/<int:pk>/<slug:action>", m5.CircleMessageActionView.as_view()),
    # --- build-61: Messenger M1 calls + privacy ---
    path("circle/calls", b61.CircleCallsView.as_view()),
    path("circle/calls/hide", gapc.CallLogHideView.as_view()),  # gap-circle
    path("circle/<int:pk>/call", b61.CirclePlaceCallView.as_view()),
    path("circle/<int:pk>/call/answer", b61.CircleAnswerCallView.as_view()),
    path("circle/calls/<int:call_id>/event", b61.CircleCallEventView.as_view()),
    path("circle/privacy", b61.CirclePrivacyView.as_view()),
    path("circle/<int:pk>/controls", b61.CircleMemberControlsView.as_view()),
    # --- M2: Groups (item 7) ---
    path("circle/groups", m2.CircleGroupsView.as_view()),
    path("circle/groups/messages/<int:mid>/<slug:action>",
         m2.CircleGroupMessageActionView.as_view()),
    path("circle/groups/polls/<int:pid>/<slug:action>",
         m2.CircleGroupPollActionView.as_view()),
    path("circle/groups/<int:pk>", m2.CircleGroupDetailView.as_view()),
    path("circle/groups/<int:pk>/members", m2.CircleGroupMembersView.as_view()),
    path("circle/groups/<int:pk>/members/<int:mid>/<slug:event>",
         m2.CircleGroupMemberActionView.as_view()),
    path("circle/groups/<int:pk>/messages", m2.CircleGroupMessagesView.as_view()),
    path("circle/groups/<int:pk>/polls", m2.CircleGroupPollsView.as_view()),
    path("circle/groups/<int:pk>/invite", m2.CircleGroupInviteView.as_view()),
    path("circle/groups/<int:pk>/leave", m2.CircleGroupLeaveView.as_view()),
    path("circle/groups/<int:pk>/report", m2.CircleGroupReportView.as_view()),
    path("circle/groups/<int:pk>/call", m2.CircleGroupCallView.as_view()),
    # catch-all for single-segment group settings — MUST be last of the
    # circle/groups/<pk>/<x> routes so the literals above win.
    path("circle/groups/<int:pk>/<slug:setting>",
         m2.CircleGroupSettingsView.as_view()),  # announcements | size-limit
    # --- M2: Status / Stories (item 8) ---
    # p3: E2E stories (per-viewer ciphertext) replace the M2 tray/author/mine
    path("circle/status", p3c.StoryTrayView.as_view()),
    path("circle/status/mine", p3c.StoryMineView.as_view()),
    path("circle/status/privacy", p3c.CirclePrivacyDefaultsView.as_view()),
    path("circle/status/mute", m2.CircleStatusMuteView.as_view()),
    path("circle/status/author/<int:uid>", p3c.StoryAuthorView.as_view()),
    path("circle/status/<int:pk>/delete", p3c.StoryDeleteView.as_view()),
    path("circle/notes", p3c.CircleNotesView.as_view()),
    path("circle/notes/clear", p3c.CircleNoteClearView.as_view()),
    path("circle/assisto/quote", p3c.AssistoQuoteView.as_view()),
    path("circle/assisto/run", p3c.AssistoRunView.as_view()),
    path("circle/status/<int:pk>/view", m2.CircleStatusViewView.as_view()),
    path("circle/status/<int:pk>/reply", m2.CircleStatusReplyView.as_view()),
    # --- M2: Extras (items 9 + 10) ---
    path("circle/broadcast", m2.CircleBroadcastView.as_view()),
    path("circle/backup", m2.CircleBackupView.as_view()),
    path("circle/devices", m2.CircleDevicesView.as_view()),
    path("circle/devices/link", m2.CircleDeviceLinkView.as_view()),
    path("circle/devices/<str:device_id>/revoke",
         m2.CircleDeviceRevokeView.as_view()),
    path("circle/scheduled/<int:pk>/cancel",
         m2.CircleScheduledCancelView.as_view()),
    path("circle/<int:pk>/settings", m2.CircleChatSettingsView.as_view()),
    path("circle/<int:pk>/scheduled", m2.CircleScheduledView.as_view()),
    # --- build-61: referral points ---
    path("referral/balance", b61.ReferralBalanceView.as_view()),
    path("referral/history", b61.ReferralHistoryView.as_view()),
    # Self-hosted WebRTC TURN/STUN credentials (Step 6 M3)
    path("rtc/turn", b61.RtcTurnView.as_view()),
    path("rtc/health", b61.RtcHealthView.as_view()),   # calls-health
    # Client startup crash/ANR report (device → owner-readable log)
    path("client/crash-report", b61.ClientCrashReportView.as_view()),
    # Telegram bot sandbox (Step 6) — inert until a token is set
    path("telegram/webhook", b61.TelegramWebhookView.as_view()),
    # #178 Cost kill-switch & feature flags (owner-only)
    path("admin/flags", b61.AdminFlagsView.as_view()),
    path("admin/flags/flip", b61.AdminFlagsFlipView.as_view()),
    # Business Model (Build 1): owner-only server-side pricing config
    path("admin/pricing", b61.PricingConfigView.as_view()),
    # Business Model (Build 3): owner-only daily P&L dashboard
    path("admin/pnl", b61.AdminPnlView.as_view()),
    path("referral/redeem", b61.ReferralRedeemView.as_view()),
    # --- build-61: Safe Journey ---
    path("journey/start", b61.JourneyStartView.as_view()),
    path("journey/active", b61.JourneyActiveView.as_view()),
    path("journey/<int:pk>/location", b61.JourneyLocationView.as_view()),
    path("journey/<int:pk>/arrived", b61.JourneyArrivedView.as_view()),
    path("journey/<int:pk>/stop", b61.JourneyStopView.as_view()),
    path("journey/<int:pk>/respond", b61.JourneyRespondView.as_view()),
    path("journey/<int:pk>/web-link", b61.JourneyWebLinkView.as_view()),
    # journey2: turn shared links off, ride details mid-trip, destination
    # from a pasted Maps link / place-name search, delete a saved place
    path("journey/<int:pk>/web-link/revoke", b61.JourneyWebLinkRevokeView.as_view()),
    path("journey/<int:pk>/ride", b61.JourneyRideView.as_view()),
    path("journey/parse-link", b61.JourneyParseLinkView.as_view()),
    path("journey/geocode", b61.JourneyGeocodeView.as_view()),
    # mapscost: paid maps calls only through the capped server proxy
    path("maps/status", vmaps.MapsStatusView.as_view()),
    path("maps/reverse", vmaps.MapsReverseView.as_view()),
    path("maps/autocomplete", vmaps.MapsAutocompleteView.as_view()),
    path("maps/search", vmaps.MapsSearchView.as_view()),  # qjourney
    path("maps/area", vmaps.MapsAreaView.as_view()),  # sjstart2
    path("maps/place", vmaps.MapsPlaceView.as_view()),
    path("maps/eta", vmaps.MapsEtaView.as_view()),
    path("maps/transit", vmaps.MapsTransitView.as_view()),  # mapapp
    path("journey/places/<int:pk>", b61.SavedPlaceDetailView.as_view()),
    # owner idea 1: guardian-requested journeys (core/guardian_journey.py)
    path("journey/requests", vg.JourneyRequestsView.as_view()),
    path("journey/requests/<int:pk>/<str:action>", vg.JourneyRequestActionView.as_view()),
    path("journey/sos", b61.JourneySosView.as_view()),
    path("journey/duress-pin", b61.JourneyDuressPinView.as_view()),
    path("journey/nearest-help", b61.JourneyNearestHelpView.as_view()),
    path("journey/places", b61.SavedPlacesView.as_view()),
    path("journey/routines", b61.JourneyRoutinesView.as_view()),
    path("journey/wellness", b61.WellnessView.as_view()),
    path("journey/wellness/ping", b61.WellnessPingView.as_view()),
    # journey100: extend, ride photo, PIN-checked SOS cancel, watcher list,
    # routine edit/delete
    path("journey/<int:pk>/extend", b61.JourneyExtendView.as_view()),
    path("journey/<int:pk>/vehicle-photo", b61.JourneyVehiclePhotoView.as_view()),
    path("journey/sos/cancel", b61.JourneySosCancelView.as_view()),
    path("journey/watching", b61.JourneyWatchingView.as_view()),
    path("journey/where-now", b61.JourneyWhereNowView.as_view()),  # sjlive
    path("journey/routines/<int:pk>", b61.JourneyRoutineDetailView.as_view()),
    # sjduring: DURING the trip — private ask, PIN arrival, watcher board
    path("journey/<int:pk>/during", sjd.DuringView.as_view()),
    path("journey/<int:pk>/answer", sjd.AnswerView.as_view()),
    path("journey/<int:pk>/arrive-pin", sjd.ArrivePinView.as_view()),
    path("journey/<int:pk>/danger-audio", sjd.DangerAudioView.as_view()),
    path("journey/arrive-pin-pref", sjd.ArrivePinPrefView.as_view()),
    path("journey/watch-board", sjd.WatchBoardView.as_view()),

    # ===== Messenger STEP 3 =====
    # 1. Contacts & invites + personal connection request (msg_contacts)
    path("messenger/contacts/match", msg.ContactsMatchView.as_view()),
    path("messenger/contacts/contract", msg.ContactHashingContractView.as_view()),
    path("messenger/invite/existing", msg.InviteExistingView.as_view()),
    path("messenger/invite/share-link", msg.InviteShareLinkView.as_view()),
    path("messenger/invite/sms", msg.InviteSmsView.as_view()),
    path("messenger/request", msg.ConnectionRequestCreateView.as_view()),
    path("messenger/request/<int:pk>/act", msg.ConnectionRequestActView.as_view()),
    path("messenger/request/<int:pk>/message",
         msg.ConnectionRequestMessageView.as_view()),
    path("messenger/request/<int:pk>/report",
         msg.ConnectionRequestReportView.as_view()),

    # 2. Communities (msg_community)
    path("community/create", msg.CommunityCreateView.as_view()),
    path("community/<int:pk>/group/create", msg.CommunityGroupCreateView.as_view()),
    path("community/group/<int:pk>", msg.CommunityGroupPatchView.as_view()),
    path("community/<int:pk>/groups", msg.CommunityGroupsListView.as_view()),
    path("community/group/<int:pk>/join", msg.CommunityGroupJoinView.as_view()),
    path("community/join-request/<int:pk>/<slug:action>",
         msg.CommunityJoinRequestActView.as_view()),
    path("community/group/<int:pk>/member/<int:uid>/remove",
         msg.CommunityMemberRemoveView.as_view()),
    path("community/group/<int:pk>/post", msg.CommunityGroupPostView.as_view()),
    path("community/<int:pk>/members", msg.CommunityMembersView.as_view()),
    path("me/show-phone", msg.MeShowPhoneView.as_view()),
    path("me/communities-who-can-msg", msg.MeWhoCanMsgView.as_view()),
    path("community/message", msg.CommunityMessageView.as_view()),
    path("community/message-request/<int:pk>/<slug:action>",
         msg.CommunityMsgReqActView.as_view()),
    path("community/message-request/<int:pk>/report",
         msg.CommunityMsgReqReportView.as_view()),
    path("community/call", msg.CommunityCallView.as_view()),

    # 3. Channels (msg_channel) — NOT E2E; follower privacy enforced
    path("channels", msg.ChannelsView.as_view()),
    path("channels/<int:pk>", msg.ChannelDetailView.as_view()),
    path("channels/<int:pk>/admins", msg.ChannelAdminsView.as_view()),
    path("channels/<int:pk>/follow", msg.ChannelFollowView.as_view()),
    path("channels/<int:pk>/unfollow", msg.ChannelUnfollowView.as_view()),
    path("channels/<int:pk>/mute", msg.ChannelMuteView.as_view()),
    path("channels/<int:pk>/my-visibility", msg.ChannelMyVisibilityView.as_view()),
    path("channels/<int:pk>/list-visibility",
         msg.ChannelListVisibilityView.as_view()),
    path("channels/<int:pk>/followers", msg.ChannelFollowersView.as_view()),
    path("channels/<int:pk>/posts", msg.ChannelPostsView.as_view()),
    path("channels/<int:pk>/posts/<int:pid>/react",
         msg.ChannelPostReactView.as_view()),
    path("channels/<int:pk>/posts/<int:pid>/view",
         msg.ChannelPostViewView.as_view()),
    path("channels/<int:pk>/posts/<int:pid>/pin",
         msg.ChannelPostPinView.as_view()),
    path("channels/<int:pk>/polls", msg.ChannelPollsView.as_view()),
    path("channels/<int:pk>/polls/<int:poll_id>/tally",
         msg.ChannelPollTallyView.as_view()),
    path("channels/<int:pk>/polls/<int:poll_id>/<slug:action>",
         msg.ChannelPollActView.as_view()),
    path("channels/<int:pk>/analytics", msg.ChannelAnalyticsView.as_view()),
    path("channels/<int:pk>/verify/request",
         msg.ChannelVerifyRequestView.as_view()),
    path("channels/<int:pk>/share-link", msg.ChannelShareLinkView.as_view()),
    # channels (2 Nov): open by link, block, new invite code
    path("channels/resolve", msg.ChannelResolveView.as_view()),
    path("channels/<int:pk>/block", msg.ChannelBlockView.as_view()),
    path("channels/<int:pk>/invite/reset", msg.ChannelInviteResetView.as_view()),
    path("admin/channels/<int:pk>/verify/<slug:action>",
         msg.ChannelVerifyGrantView.as_view()),

    # 4. Moderation + owner-admin (msg_moderation) — public surfaces only
    path("moderation/report", msg.ModerationReportView.as_view()),
    path("moderation/<int:pk>/appeal", msg.ModerationAppealView.as_view()),
    path("admin/moderation/queue", msg.AdminQueueView.as_view()),
    path("admin/moderation/<int:pk>", msg.AdminItemDetailView.as_view()),
    path("admin/moderation/<int:pk>/action", msg.AdminItemActionView.as_view()),
    path("admin/moderation/<int:pk>/reopen", msg.AdminItemReopenView.as_view()),
    path("admin/users", msg.AdminUsersView.as_view()),
    path("admin/users/<int:pk>/public", msg.AdminUserPublicView.as_view()),
    path("admin/users/<int:pk>/action", msg.AdminUserActionView.as_view()),

    # 5. Messenger FULL-UI — hub-⋮ + chat-⋮ actions (msg_messenger_ui)
    path("messenger/starred", msg.StarredView.as_view()),
    path("messenger/link/start", msg.LinkStartView.as_view()),
    path("messenger/link/confirm", msg.LinkConfirmView.as_view()),
    path("messenger/linked-devices", msg.LinkedDevicesView.as_view()),
    path("messenger/linked-devices/<str:device_id>/revoke",
         msg.LinkedDeviceRevokeView.as_view()),
    path("messenger/call-link", msg.CallLinkView.as_view()),
    path("messenger/schedule-call", msg.ScheduleCallView.as_view()),
    path("messenger/group-call", msg.GroupCallView.as_view()),
    path("messenger/chat/<int:member_id>/report", msg.ChatReportView.as_view()),
    path("messenger/read-all", msg.ReadAllView.as_view()),
    path("messenger/chat/<int:member_id>/settings", msg.ChatThemeView.as_view()),
    path("messenger/lists", msg.ChatListsView.as_view()),
    path("messenger/lists/<int:pk>", msg.ChatListDetailView.as_view()),
    path("messenger/broadcast-lists", msg.BroadcastListsView.as_view()),
    path("messenger/broadcast-lists/<int:pk>/send",
         msg.BroadcastSendView.as_view()),

    # Stolen-While-Unlocked Protection (server is source of truth)
    path("security/state", secv.SecurityStateView.as_view()),
    path("security/pin/set", secv.SecurityPinSetView.as_view()),
    path("security/pin/verify", secv.SecurityPinVerifyView.as_view()),
    path("security/action", secv.SecurityActionView.as_view()),
    path("security/action/<int:pk>/cancel", secv.SecurityActionCancelView.as_view()),
    path("security/action/<int:pk>/approve", secv.SecurityActionApproveView.as_view()),
    path("security/signal", secv.SecuritySignalView.as_view()),
    path("security/arm", secv.SecurityArmView.as_view()),
    path("security/approver", secv.SecuritySetApproverView.as_view()),

    # Anti-theft Batch 4 — stolen-IMEI registry + used-phone check + sell transfer
    path("registry/report-stolen", reg.ReportStolenView.as_view()),
    path("registry/recover", reg.RecoverView.as_view()),
    path("registry/check", reg.CheckView.as_view()),
    path("registry/neir-status", reg.NeirStatusView.as_view()),
    path("registry/tac", reg.TacLookupView.as_view()),
    path("sale/create", reg.SaleCreateView.as_view()),
    path("sale/authorize", reg.SaleAuthorizeView.as_view()),
    path("sale/accept", reg.SaleAcceptView.as_view()),
    path("sale/mine", reg.SaleMineView.as_view()),

    # Anti-theft Batch 5 — lost/stolen server-side (heartbeat, events, lost-mode)
    path("security/heartbeat", lost.HeartbeatView.as_view()),
    path("security/events", lost.CapturedEventsView.as_view()),
    path("security/lost-mode", lost.LostModeView.as_view()),
    path("security/lost-phone", lost.LostPhoneView.as_view()),
    path("security/event/<int:pk>/photo", lost.CapturedPhotoView.as_view()),
    # Recovery helpers (text + PDF; honest/coarse)
    path("recovery/gd-draft", lost.GdDraftView.as_view()),
    path("recovery/sp-letter", lost.SpLetterView.as_view()),
    path("recovery/evidence.pdf", lost.EvidencePdfView.as_view()),
    path("recovery/police-stations", lost.PoliceStationsView.as_view()),

    # ---- a6-leftovers ----
    # AdMob client config (key-gated; TEST ids until the owner saves real ones)
    path("ads/config", ads_views.AdsConfigView.as_view()),

    # ---- a1-priority ----
    # Owner DEFAULT home quick buttons (edited in /admin/pricing)
    path("app/home-defaults", b61.HomeDefaultsView.as_view()),

    # ---- a3-voice ---- Part 3 Assisto Voice (wake-word config, key-gated)
    path("voice/config", voicev.VoiceConfigView.as_view()),
    path("voice/transcribe", voicev.VoiceTranscribeView.as_view()),  # aifinal round 2
    path("voice/youtube", voicev.VoiceYoutubeView.as_view()),
    path("voice/route", voicev.VoiceRouteView.as_view()),  # wakeword: AI router -> fixed actions
    # ---- k1-wake ---- on-device "Hey Assisto" model files (public, manifest-listed)
    path("voice/wake-model/<str:name>", voicev.WakeModelFileView.as_view()),
]

# ---- a2-cctv ---- CCTV Part 4 round 2: camera settings, device heartbeat /
# config / pair, EOD cash check, POS void, WebRTC live-view SIGNALING (no media).
from . import shop_ops_views as shopops  # noqa: E402
from . import cctv_traffic_views as cctvguard  # noqa: E402  (cctvguard)
from . import sale_void_views as salevoid  # noqa: E402
urlpatterns += [
    path("shop/cameras/<int:pk>", shopops.ShopCameraDetailView.as_view()),
    path("shop/pair/check", shopops.ShopPairCheckView.as_view()),
    path("shop/heartbeat", shopops.ShopHeartbeatView.as_view()),
    path("shop/config", shopops.ShopDeviceConfigView.as_view()),
    path("shop/sites/<int:pk>/eod", shopops.ShopEodView.as_view()),
    path("shop/live/start", shopops.ShopLiveStartView.as_view()),
    path("shop/live/pending", shopops.ShopLivePendingView.as_view()),
    path("shop/live/<int:pk>/signal", shopops.ShopLiveSignalView.as_view()),
    path("shop/live/<int:pk>/end", shopops.ShopLiveEndView.as_view()),
    path("shop/live/<int:pk>/touch", shopops.ShopLiveTouchView.as_view()),
    # cctvguard (order G): traffic meter, relay cap, vendor live SD/HD + idle stop
    path("shop/live/<int:pk>/usage", cctvguard.ShopLiveUsageView.as_view()),
    path("cctv/usage", cctvguard.CctvUsageView.as_view()),
    path("cctv/extra-pack", cctvguard.CctvExtraPackView.as_view()),   # cctvcap
    path("watchman/cameras/<int:pk>/vendor_live", cctvguard.VendorLiveStartView.as_view()),
    path("watchman/cameras/<int:pk>/vendor_live/<str:vid>/touch",
         cctvguard.VendorLiveTouchView.as_view()),
    path("watchman/cameras/<int:pk>/vendor_live/<str:vid>/end",
         cctvguard.VendorLiveEndView.as_view()),
    path("business/sales/<int:pk>/void", salevoid.SaleVoidView.as_view()),
]
# ---- /a2-cctv ----
# ---- cctvphone ---- an old Android phone as an Assisto camera
from . import phonecam_views as phonecam  # noqa: E402
urlpatterns += [
    path("shop/phonecam/pair", phonecam.PhoneCamPairView.as_view()),
    path("shop/phonecam/claim", phonecam.PhoneCamClaimView.as_view()),
    path("shop/phonecam/unbind", phonecam.PhoneCamUnbindView.as_view()),
    path("shop/phonecam/<int:pk>", phonecam.PhoneCamSettingsView.as_view()),
    path("shop/shopbox/download", phonecam.ShopBoxDownloadView.as_view()),  # cctvtoday
]

# cctvplay: remote playback of phone-camera clips (+ continuous recording)
from . import phonecam_clips_views as pcclips  # noqa: E402
urlpatterns += [
    path("shop/events/<int:pk>/clip/full", pcclips.EventFullClipView.as_view()),
    path("shop/phonecam/video", pcclips.PhoneCamVideoUploadView.as_view()),
    path("shop/phonecam/timeline", pcclips.PhoneCamTimelineView.as_view()),
    path("shop/phonecam/<int:pk>/recording", pcclips.PhoneCamRecordingView.as_view()),
    path("shop/phonecam/<int:pk>/recording/clip",
         pcclips.PhoneCamRecordingClipView.as_view()),
]

# ---- cctvprice ---- CCTV plan on Google Play (flag cctv_watchman)
from . import cctv_plan_views as cpv  # noqa: E402
urlpatterns += [
    path("shop/cctv-plan", cpv.CctvPlanView.as_view()),
    path("shop/cctv-plan/addon-cameras", cpv.CctvPlanAddonCamerasView.as_view()),
]

# ---- cctv1 ---- Home & shop watchman phase 1 (flag cctv_watchman)
from . import watchman_views as wm  # noqa: E402
from . import cctv_alerts  # noqa: E402  (cctvalerts)
from . import cashguard_views as cg  # noqa: E402
urlpatterns += [
    path("shop/watchman", wm.WatchmanOverviewView.as_view()),
    path("shop/watchman/setup", wm.WatchmanSetupView.as_view()),
    path("shop/watchman/clips", wm.WatchmanClipsView.as_view()),  # gap-cctv D4
    path("shop/cameras/<int:pk>/check", wm.CameraCheckView.as_view()),
    path("shop/cameras/<int:pk>/zones", wm.CameraZonesView.as_view()),
    # cctvalerts (W3): per-camera alert-type switches + honest vendor support
    path("shop/cameras/<int:pk>/alert-types", cctv_alerts.CameraAlertTypesView.as_view()),
    path("shop/cameras/<int:pk>/preview", wm.CameraPreviewView.as_view()),
    path("shop/cameras/<int:pk>/imou", wm.CameraImouView.as_view()),
    path("shop/sites/<int:pk>/discover", wm.SiteDiscoverView.as_view()),
    path("shop/sites/<int:pk>/viewers", wm.SiteViewersView.as_view()),
    path("shop/sites/<int:pk>/viewers/<int:uid>", wm.SiteViewerDeleteView.as_view()),
    path("shop/gateway/tasks", wm.GatewayTasksView.as_view()),
    path("shop/gateway/tasks/<int:pk>/status", wm.TaskStatusView.as_view()),
    path("shop/gateway/tasks/<int:pk>/result", wm.GatewayTaskResultView.as_view()),
    path("shop/imou/callback/<str:token>", wm.ImouCallbackView.as_view()),
    path("cctv/imou/oauth/callback", wm.ImouOAuthCallbackView.as_view()),
    # cashguard (Smart Cash Guard, owner 28 Oct)
    path("shop/clips", cg.ShopClipUploadView.as_view()),
    path("shop/events/<int:pk>/clip", cg.EventClipView.as_view()),
    path("shop/events/<int:pk>/clip/viewed", cg.EventClipViewedView.as_view()),
    path("shop/sites/<int:pk>/away", cg.SiteAwayView.as_view()),
    path("shop/cashguard", cg.CashGuardOverviewView.as_view()),
    path("shop/cameras/<int:pk>/ezviz", cg.CameraEzvizView.as_view()),
]
# ---- cctvx ---- CCTV extras (owner 28 Oct)
from . import cctvx_views as cx  # noqa: E402
from . import cctv_evidence as cev  # noqa: E402  (cctvevidence W7)
urlpatterns += [
    path("shop/sites/<int:pk>/guard", cx.GuardSettingsView.as_view()),
    path("shop/sites/<int:pk>/guard/report", cx.GuardReportView.as_view()),
    path("shop/sites/<int:pk>/privacy-kit", cx.PrivacyKitView.as_view()),
    path("shop/cameras/<int:pk>/placement", cx.CameraPlacementView.as_view()),
    path("shop/guard/inbox", cx.GuardInboxView.as_view()),
    path("shop/events/<int:pk>", cx.EventDetailView.as_view()),
    path("shop/events/<int:pk>/opened", cx.EventOpenedView.as_view()),
    path("shop/events/<int:pk>/siren", cx.EventSirenView.as_view()),
    path("shop/events/<int:pk>/share-targets", cx.ShareTargetsView.as_view()),
    path("shop/events/<int:pk>/clip/share", cx.ClipShareView.as_view()),
    path("shop/events/<int:pk>/evidence", cx.EventEvidenceView.as_view()),
    # ---- cctvevidence (W7) ----
    path("shop/cameras/<int:pk>/recording", cev.CameraRecordingView.as_view()),
    path("shop/cameras/<int:pk>/video-addon", cev.CameraVideoAddonView.as_view()),
    path("shop/sites/<int:pk>/address", cev.SiteAddressView.as_view()),
    path("shop/events/<int:pk>/sd-clip", cev.EventSdClipView.as_view()),
]
# ---- cctvescalate ---- CCTV escalation plus (owner CCTV order 3 Nov, C3-C6)
from . import cctv_escalate_views as cesc  # noqa: E402
urlpatterns += [
    path("shop/events/<int:pk>/deter", cesc.EventDeterView.as_view()),
    path("shop/sites/<int:pk>/warn-clip", cesc.WarnClipView.as_view()),
    path("shop/cameras/<int:pk>/deter", cesc.CameraDeterView.as_view()),
]
# ---- cctvarm ---- auto guard: family away/home, shop closed, no-movement, SOS live
from . import cctv_arm_views as carm  # noqa: E402
urlpatterns += [
    path("shop/sites/<int:pk>/arm", carm.SiteArmView.as_view()),
    path("shop/arm/mine", carm.MyArmView.as_view()),
    path("shop/arm/consent", carm.ArmConsentView.as_view()),
    path("shop/arm/presence", carm.ArmPresenceView.as_view()),
    path("shop/arm/sos-live", carm.SosLiveView.as_view()),
]
# ---- cctvactivity ---- CCTV activity brain (owner CCTV order 3 Nov, W10)
from . import cctv_activity as cact  # noqa: E402
urlpatterns += [
    path("shop/sites/<int:pk>/activity", cact.ActivityView.as_view()),
    path("shop/sites/<int:pk>/activity/settings", cact.ActivitySettingsView.as_view()),
    path("shop/sites/<int:pk>/activity/confirm", cact.ActivityConfirmView.as_view()),
    path("shop/sites/<int:pk>/visitors", cact.VisitorLogView.as_view()),
    path("shop/sites/<int:pk>/timelapse", cact.TimelapseView.as_view()),
]
# ---- cctvteam (W11) ---- multi-site grid, roles, share links, access log,
# private neighbourhood watch (flags cctv_watchman + home_watchman)
from . import cctv_team_views as ctv  # noqa: E402
urlpatterns += [
    path("shop/grid", ctv.GridView.as_view()),
    path("shop/cameras/<int:pk>/still", ctv.CameraStillView.as_view()),
    path("shop/sites/<int:pk>/roles", ctv.ViewerRolesView.as_view()),
    path("shop/sites/<int:pk>/viewers/<int:uid>/role", ctv.ViewerRoleView.as_view()),
    path("shop/sites/<int:pk>/access-log", ctv.AccessLogView.as_view()),
    path("shop/sites/<int:pk>/share-links", ctv.ShareLinksView.as_view()),
    path("shop/share-links/<int:pk>/revoke", ctv.ShareLinkRevokeView.as_view()),
    path("shop/watch/groups", ctv.WatchGroupsView.as_view()),
    path("shop/watch/posts", ctv.WatchPostsView.as_view()),
    path("shop/watch/posts/<int:pk>", ctv.WatchPostDeleteView.as_view()),
    path("shop/watch/posts/<int:pk>/report", ctv.WatchReportView.as_view()),
    path("shop/watch/block", ctv.WatchBlockView.as_view()),
]
# ---- /cctvteam ----
# ---- /cctv1 ----

# ---- m1-messenger ---- real backends for the 1:1 / group / community ⋮ menus
# and the Messenger settings screens. PREPENDED so the literal group routes win
# over the single-segment `circle/groups/<pk>/<slug:setting>` catch-all above.
from . import views_m1_messenger as m1  # noqa: E402
from . import views_m1_routes as m1r  # noqa: E402
urlpatterns[:0] = [
    # 1:1
    path("circle/<int:pk>/info", m1.ChatInfoView.as_view()),
    path("circle/<int:pk>/clear", m1.ChatClearView.as_view()),
    # group ⋮
    path("circle/groups/<int:pk>/mute", m1.GroupMuteView.as_view()),
    path("circle/groups/<int:pk>/disappearing",
         m1.GroupDisappearingView.as_view()),
    path("circle/groups/<int:pk>/theme", m1.GroupThemeView.as_view()),
    path("circle/groups/<int:pk>/favourite", m1.GroupFavouriteView.as_view()),
    path("circle/groups/<int:pk>/clear", m1.GroupClearView.as_view()),
    path("circle/groups/<int:pk>/export", m1.GroupExportView.as_view()),
    path("circle/groups/<int:pk>/ai/<slug:task>", m1.GroupAiView.as_view()),
    path("circle/groups/<int:pk>/messages/<int:mid>/<slug:action>",
         m1.GroupMessageActView.as_view()),
    # community ⋮
    path("community/<int:pk>/notifications",
         m1.CommunityNotificationsView.as_view()),
    path("community/<int:pk>/leave", m1.CommunityLeaveView.as_view()),
    # account
    path("circle/account/two-step", m1.TwoStepView.as_view()),
    path("circle/account/two-step/verify", m1.TwoStepVerifyView.as_view()),
    path("circle/account/change-number", m1.ChangeNumberStatusView.as_view()),
    path("circle/account/change-number/request",
         m1.ChangeNumberRequestView.as_view()),
    path("circle/account/change-number/confirm",
         m1.ChangeNumberConfirmView.as_view()),
    # privacy: message requests (stranger first messages, ciphertext only)
    path("circle/message-requests", m1.MessageRequestsView.as_view()),
    path("circle/message-requests/<int:pk>", m1.MessageRequestsView.as_view()),
    # settings
    path("circle/settings/notifications", m1.NotificationPrefsView.as_view()),
    path("circle/settings/calls", m1.CallPrefsView.as_view()),
    path("circle/settings/storage", m1.StoragePrefsView.as_view()),
    # chat list + community request inbox
    path("circle/chats", m1r.CircleChatsView.as_view()),
    path("community/message-requests",
         m1r.CommunityMessageRequestsListView.as_view()),
    # group: canonical NESTED shapes (old flat routes stay as aliases)
    path("circle/groups/<int:pk>/polls/<int:pid>/<slug:action>",
         m1r.GroupPollActNestedView.as_view()),
    path("circle/groups/<int:pk>/members/<int:mid>",
         m1r.GroupMemberNestedView.as_view()),
    path("circle/groups/<int:pk>/media", m1r.GroupMediaView.as_view()),
    # family accounting (integer poisha)
    path("family/accounting/summary", m1r.FamSummaryView.as_view()),
    path("family/accounting/expenses", m1r.FamExpensesView.as_view()),
    path("family/accounting/expenses/delete",
         m1r.FamExpenseDeleteView.as_view()),
    # mock19: edit a spend (who added it / a family admin; kept in the history)
    path("family/accounting/expenses/edit", m1r.FamExpenseEditView.as_view()),
    path("family/accounting/pool", m1r.FamPoolView.as_view()),
    path("family/accounting/pool/contribute",
         m1r.FamPoolContributeView.as_view()),
    path("family/accounting/settle", m1r.FamSettleView.as_view()),
    # gap-familycare: named goals of a shared family ledger
    path("family/accounting/goals", m1r.FamGoalsView.as_view()),
    path("family/accounting/goals/<int:gid>/<str:action>", m1r.FamGoalActionView.as_view()),
    # famledger: the shared family ledger's audit (who added / removed / settled)
    path("family/accounting/history", m1r.FamHistoryView.as_view()),
    # notification centre, journey, disaster, medicine-db
    path("notif/reminders/<str:item_id>/done",
         m1r.NotifReminderDoneView.as_view()),
    path("journey/<int:pk>/timeline", m1r.JourneyTimelineView.as_view()),
    path("disaster/feed", m1r.DisasterFeedView.as_view()),
    path("medicine-db/report", m1r.MedicineDbReportView.as_view()),
    # connection-request list (GET; POST create unchanged) + channel discover
    path("messenger/request", m1r.ConnectionRequestsView.as_view()),
    path("channels/discover", m1r.ChannelDiscoverView.as_view()),
]
# ---- /m1-messenger ----

# ---- o1-otp ---- SMS OTP: status / request / resend / verify / login / reset.
from . import views_otp as otpv  # noqa: E402
urlpatterns += [
    path("auth/otp/status", otpv.OtpStatusView.as_view()),
    path("auth/otp/resend", otpv.OtpRequestView.as_view()),
    path("auth/otp/verify", otpv.OtpVerifyView.as_view()),
    path("auth/otp/login", otpv.OtpLoginView.as_view()),
    path("auth/otp/reset", otpv.OtpResetView.as_view()),
    # smsotp: email OTP backup
    path("auth/otp/email/request", otpv.OtpEmailRequestView.as_view()),
    path("auth/otp/email/confirm", otpv.OtpEmailConfirmView.as_view()),
    path("auth/otp/email/me", otpv.OtpEmailMeView.as_view()),
]
# ---- /o1-otp ----
# emailrel: one-click unsubscribe for bulk email (reports); public, signed token
from . import views_email as emailv  # noqa: E402
urlpatterns += [path("email/unsubscribe", emailv.unsubscribe)]

# ---- v1-vehicle ---- Vehicle tracking: GT06/Teltonika trackers, live map,
# 24h route + trips, engine cut (PIN + speed gate + approval), grants, OBD,
# AI trip summary, Car Mode trips, Business fleet dashboard.
from . import views_vehicle as veh  # noqa: E402
from . import views_vehicle_sale as vsale  # noqa: E402  vehicle-sale
from . import views_vehicle100 as veh100  # noqa: E402
urlpatterns += [
    path("vehicle/config", veh.VehicleConfigView.as_view()),
    path("vehicle/trackers", veh.TrackerListView.as_view()),
    path("vehicle/trackers/<int:pk>", veh.TrackerDetailView.as_view()),
    path("vehicle/trackers/<int:pk>/route", veh.TrackerRouteView.as_view()),
    path("vehicle/trackers/<int:pk>/trips", veh.TrackerTripsView.as_view()),
    path("vehicle/trackers/<int:pk>/commands", veh.TrackerCommandView.as_view()),
    # vehicle-sale (REMAINING_WORK new-11, mockup 84; switch vehicle_safe_sale)
    path("vehicle/trackers/<int:pk>/sell", vsale.VehicleSellView.as_view()),
    path("vehicle/trackers/<int:pk>/cut-verify", vsale.VehicleCutVerifyView.as_view()),
    path("vehicle/sales/accept", vsale.VehicleSaleAcceptView.as_view()),
    path("vehicle/sales/mine", vsale.VehicleSalesMineView.as_view()),
    path("vehicle/sales/<int:pk>", vsale.VehicleSaleDetailView.as_view()),
    path("vehicle/sales/<int:pk>/confirm", vsale.VehicleSaleConfirmView.as_view()),
    path("vehicle/sales/<int:pk>/cancel", vsale.VehicleSaleCancelView.as_view()),
    path("vehicle/trackers/<int:pk>/audit", veh.TrackerAuditView.as_view()),
    path("vehicle/trackers/<int:pk>/history", veh.TrackerHistoryView.as_view()),
    path("vehicle/trackers/<int:pk>/grants", veh.TrackerGrantsView.as_view()),
    path("vehicle/trackers/<int:pk>/grants/<int:gid>", veh.TrackerGrantDeleteView.as_view()),
    path("vehicle/trackers/<int:pk>/obd", veh.TrackerObdView.as_view()),
    path("vehicle/trackers/<int:pk>/ai-summary", veh.TrackerAiSummaryView.as_view()),
    path("vehicle/commands/<int:cid>/approve", veh.CommandApproveView.as_view()),
    path("vehicle/commands/<int:cid>/cancel", veh.CommandCancelView.as_view()),
    path("vehicle/obd/decode", veh.ObdDecodeView.as_view()),
    path("vehicle/carmode/trip", veh.CarModeTripView.as_view()),
    path("vehicle/fleet", veh.FleetDashboardView.as_view()),
    # veh100: 2nd engine-cut confirmation, share links, reports, drivers,
    # maintenance, setup guide
    path("vehicle/commands/<int:cid>/confirm", veh.CommandConfirmView.as_view()),
    path("vehicle/trackers/<int:pk>/share", veh100.TrackerShareView.as_view()),
    path("vehicle/trackers/<int:pk>/share/<int:lid>", veh100.TrackerShareRevokeView.as_view()),
    path("vehicle/trackers/<int:pk>/report", veh100.TrackerReportView.as_view()),
    path("vehicle/trackers/<int:pk>/driver", veh100.TrackerDriverView.as_view()),
    path("vehicle/drivers/<int:did>/report", veh100.DriverReportView.as_view()),
    path("vehicle/maintenance", veh100.MaintenanceView.as_view()),
    path("vehicle/setup-guide", veh100.SetupGuideView.as_view()),
    # tracker-wizard (mockup 29): capability table, per-model SMS plan, status
    path("vehicle/wizard/models", trackwiz.WizardModelsView.as_view()),
    path("vehicle/wizard/plan", trackwiz.WizardPlanView.as_view()),
    path("vehicle/wizard/status/<int:pk>", trackwiz.WizardStatusView.as_view()),
]
# ---- /v1-vehicle ----

# ---- d1-discover ----
from . import views_discover as disc  # noqa: E402

urlpatterns += [
    path("discover/cards", disc.DiscoverCardsView.as_view()),
    path("discover/track", disc.DiscoverTrackView.as_view()),
    path("admin/discover/cards", disc.AdminDiscoverCardsView.as_view()),
    path("admin/discover/cards/<int:pk>", disc.AdminDiscoverCardView.as_view()),
    path("admin/discover/cards/<int:pk>/image", disc.AdminDiscoverImageView.as_view()),
    path("admin/discover/cards/<int:pk>/report", disc.AdminDiscoverReportView.as_view()),
    path("admin/discover/cards/<int:pk>/report.<str:fmt>",
         disc.AdminDiscoverReportExportView.as_view()),
    path("admin/discover/reorder", disc.AdminDiscoverReorderView.as_view()),
    path("admin/discover/meta", disc.AdminDiscoverMetaView.as_view()),
    path("admin/discover/preview", disc.AdminDiscoverPreviewView.as_view()),
]
# ---- /d1-discover ----

# ---- c1-contacts ----
urlpatterns += [
    path("messenger/contacts/lookup", msg.ContactLookupView.as_view()),
]
# ---- /c1-contacts ----

# ---- m3-circle ----
from . import views_m3_circle as m3c  # noqa: E402
urlpatterns += [
    path("circle/invite/redeem", m3c.CircleInviteRedeemView.as_view()),
]
# ---- /m3-circle ----

# ---- mr1 ---- My Circle message requests (WhatsApp-like)
from . import views_mr1 as mr1  # noqa: E402
urlpatterns += [
    path("circle/message-request/start", mr1.MessageRequestStartView.as_view()),
    path("circle/request/<int:pk>/msgreq", mr1.MessageRequestActView.as_view()),
]
# ---- /mr1 ----

# ---- fcelder ---- Silent Watch + Elder setup by a child (MUST precede router.urls: family/<pk>)
from . import views_silent_watch as swv  # noqa: E402
urlpatterns += [
    path("family/silent-watch", swv.SilentWatchView.as_view()),
    path("family/silent-watch/token", swv.SilentWatchTokenView.as_view()),
    path("family/silent-watch/ok", swv.SilentWatchOkView.as_view()),
    path("family/silent-watch/alert", swv.SilentWatchAlertView.as_view()),
    path("family/silent-watch/alerts/<int:pk>/ack", swv.SilentWatchAckView.as_view()),
    path("family/silent-watch/test", swv.SilentWatchTestView.as_view()),
    path("family/elder-setup", swv.ElderSetupView.as_view()),
    path("family/elder-setup/<str:code>", swv.ElderSetupCodeView.as_view()),
    path("family/elder-setup/<str:code>/accept", swv.ElderSetupAcceptView.as_view()),
]
# ---- /fcelder ----
urlpatterns += router.urls

# ---- ps1-photo ---- Photo Studio: config, safety, entry ad, jobs (funding taken
# first), rewarded-ad tickets + AdMob SSV callback, cloud run, export gate, owner P&L.
from . import views_ps1_photo as ps1  # noqa: E402
urlpatterns += [
    path("photo-studio/config", ps1.PhotoStudioConfigView.as_view()),
    path("photo-studio/safety", ps1.PhotoStudioSafetyView.as_view()),
    path("photo-studio/entry-ad", ps1.PhotoStudioEntryAdView.as_view()),
    path("photo-studio/jobs", ps1.PhotoStudioJobsView.as_view()),
    path("photo-studio/jobs/<int:pk>", ps1.PhotoStudioJobView.as_view()),
    path("photo-studio/jobs/<int:pk>/ad-ticket", ps1.PhotoStudioTicketView.as_view()),
    path("photo-studio/jobs/<int:pk>/fund", ps1.PhotoStudioFundView.as_view()),
    path("photo-studio/jobs/<int:pk>/run", ps1.PhotoStudioRunView.as_view()),
    path("photo-studio/jobs/<int:pk>/unlock", ps1.PhotoStudioUnlockView.as_view()),
    path("photo-studio/jobs/<int:pk>/report", ps1.PhotoStudioReportView.as_view()),  # d1-photo v2
    path("ads/ssv", ps1.AdMobSsvView.as_view()),
    path("admin/photo-studio/pnl", ps1.AdminPhotoStudioPnlView.as_view()),
    # ---- p2-photo ---- on-device AI model: manifest + resumable file download
    path("photo-studio/model", ps1.PhotoModelManifestView.as_view()),
    path("photo-studio/model/<str:name>", ps1.PhotoModelFileView.as_view()),
    # ---- /p2-photo ----
]
# ---- /ps1-photo ----

# ---- w1-webphoto ---- the app claims a lifeassisto.com/photo result by its
# deep-link token (login, once, <= 1h) into a Photo Studio job (normal gate).
from . import views_w1_webphoto as w1wp  # noqa: E402
urlpatterns += [
    path("web-photo/claim", w1wp.WebPhotoClaimView.as_view()),
]
# ---- /w1-webphoto ----

# ---- h1-home ---- image in chat: on-device first; detailed cloud vision answer
# funded by the ps1 ad-ticket/SSV ledger (free) or the monthly pool (paid).
from . import views_h1_home as h1  # noqa: E402
urlpatterns += [
    path("chat-vision/config", h1.ChatVisionConfigView.as_view()),
    path("chat-vision/jobs", h1.ChatVisionJobsView.as_view()),
    path("chat-vision/jobs/<int:pk>", h1.ChatVisionJobView.as_view()),
    path("chat-vision/jobs/<int:pk>/ad-ticket", h1.ChatVisionTicketView.as_view()),
    path("chat-vision/jobs/<int:pk>/fund", h1.ChatVisionFundView.as_view()),
    path("chat-vision/jobs/<int:pk>/answer", h1.ChatVisionAnswerView.as_view()),
]
# ---- /h1-home ----
# ---- f1-founders ---- in-app "Send feedback / report a problem" (own reports
# only; screenshots via signed media). Founding Members are owner-panel only.
from . import views_f1_feedback as f1fb  # noqa: E402
urlpatterns += [
    path("feedback", f1fb.FeedbackView.as_view()),
    path("feedback/<int:pk>", f1fb.FeedbackDetailView.as_view()),
]
# ---- /f1-founders ----

# ---- c3-msg ---- ticks (receipts), seen, notification pull, message info,
# mark unread, presence/typing snapshot (live presence + typing ride the
# shared rt/events queue; views_c3_msg registers its producers there).
# PREPENDED so the literal paths win over the
# circle/messages/<pk>/<action> and circle/groups/<pk>/<setting> catch-alls.
from . import views_c3_msg as c3m  # noqa: E402
urlpatterns[:0] = [
    path("circle/receipts", c3m.ReceiptsView.as_view()),
    path("circle/receipts/sync", c3m.ReceiptsSyncView.as_view()),
    path("circle/<int:pk>/seen", c3m.ChatSeenView.as_view()),
    path("circle/groups/<int:pk>/seen", c3m.GroupChatSeenView.as_view()),
    path("circle/messages/<int:pk>/info", c3m.MessageInfoView.as_view()),
    path("circle/chats/unread", c3m.ChatUnreadFlagView.as_view()),
    path("circle/notify/pull", c3m.NotifyPullView.as_view()),
    path("circle/rt/state", c3m.RtStateView.as_view()),
]
# ---- /c3-msg ----
# ---- c2-calls ---- REAL call signalling + the shared real-time event queue
# (call.* here; presence.* / typing.* producers + the presence heartbeat
# poll hook are registered by views_c3_msg).
from . import views_c2_calls as c2calls  # noqa: E402
urlpatterns += [
    path("rt/events", c2calls.RtEventsView.as_view()),
    path("rt/send", c2calls.RtSendView.as_view()),
    path("circle/calls/incoming", c2calls.IncomingCallsView.as_view()),
    path("circle/calls/<int:call_id>", c2calls.CallStatusView.as_view()),
    path("circle/calls/<int:call_id>/quality", c2calls.CallQualityView.as_view()),  # callsbar
]
# ---- group-calls ---- My Circle group calls (mesh, up to 8)
from . import views_group_calls as gcalls  # noqa: E402
urlpatterns += [
    path("circle/group-calls", gcalls.GroupCallStartView.as_view()),
    path("circle/group-calls/candidates", gcalls.GroupCallCandidatesView.as_view()),
    path("circle/group-calls/<int:pk>", gcalls.GroupCallDetailView.as_view()),
    path("circle/group-calls/<int:pk>/invite", gcalls.GroupCallInviteView.as_view()),
    path("circle/group-calls/<int:pk>/join", gcalls.GroupCallJoinView.as_view()),
    path("circle/group-calls/<int:pk>/leave", gcalls.GroupCallLeaveView.as_view()),
    path("circle/group-calls/<int:pk>/media", gcalls.GroupCallMediaView.as_view()),
    path("circle/group-calls/group/<int:gid>", gcalls.GroupLiveCallView.as_view()),
# ---- /group-calls ----
]
# ---- remote-support ---- "help on your phone" engine (row 60; mockup 04, held)
from . import views_remote_support as rsupport  # noqa: E402
urlpatterns += [
    path("remote-support", rsupport.SupportListView.as_view()),
    path("remote-support/code", rsupport.SupportCodeView.as_view()),
    path("remote-support/join-code", rsupport.SupportJoinCodeView.as_view()),
    path("remote-support/history", rsupport.SupportHistoryView.as_view()),
    path("remote-support/<int:pk>", rsupport.SupportDetailView.as_view()),
    path("remote-support/<int:pk>/accept", rsupport.SupportAcceptView.as_view()),
    path("remote-support/<int:pk>/decline", rsupport.SupportDeclineView.as_view()),
    path("remote-support/<int:pk>/end", rsupport.SupportEndView.as_view()),
    path("remote-support/<int:pk>/call", rsupport.SupportCallView.as_view()),
]
# ---- /remote-support ----
# ---- meetings ---- office / team meetings engine (row 60; mockup 05, held)
from . import views_meetings as meetings  # noqa: E402
urlpatterns += [
    path("meetings", meetings.MeetingsView.as_view()),
    path("meetings/join-code", meetings.MeetingJoinCodeView.as_view()),
    path("meetings/<int:pk>", meetings.MeetingDetailView.as_view()),
    path("meetings/<int:pk>/admit", meetings.MeetingAdmitView.as_view()),
    path("meetings/<int:pk>/deny", meetings.MeetingDenyView.as_view()),
    path("meetings/<int:pk>/remove", meetings.MeetingRemoveView.as_view()),
    path("meetings/<int:pk>/enter", meetings.MeetingEnterView.as_view()),
    path("meetings/<int:pk>/leave", meetings.MeetingLeaveView.as_view()),
    path("meetings/<int:pk>/end", meetings.MeetingEndView.as_view()),
    path("meetings/<int:pk>/notes", meetings.MeetingNotesView.as_view()),
    path("meetings/<int:pk>/minutes", meetings.MeetingMinutesView.as_view()),
    path("meetings/<int:pk>/minutes/send", meetings.MeetingMinutesSendView.as_view()),
]
# ---- /meetings ----
# ---- /c2-calls ----
# ---- b2-badges ---- bell / Reminders-tab badge watermark (opening clears
# the badge; items stay unread until tapped; SOS/family alerts keep counting)
urlpatterns += [
    path("notif/opened", views.notif_opened),
]
# ---- /b2-badges ----

# ---- e2-keys ---- per-user public key directory: peer key lookup (live) +
# silent key_request. PREPENDED so the literal paths win over catch-alls.
from . import views_e2_keys as e2k  # noqa: E402
urlpatterns[:0] = [
    path("circle/keys/peer/<int:pk>", e2k.CirclePeerKeyView.as_view()),
    path("circle/keys/request", e2k.CircleKeyRequestView.as_view()),
    path("circle/keys/users", e2k.CircleUserKeysView.as_view()),
]
# ---- /e2-keys ----
# ---- t1-ticks ---- My Circle minimum-version gate (+ peer build banner).
from . import views_t1_ticks as t1ticks  # noqa: E402
urlpatterns[:0] = [
    path("circle/t1/gate", t1ticks.McGateView.as_view()),
]
# ---- /t1-ticks ----
# ---- b6-antitheft ---- Batch 6: native always-on Lost/Stolen engine (opt-in,
# per-phone engine token for ingestion; alerts only to owner + approved family).
from . import views_antitheft as atv  # noqa: E402
from . import views_at_remote as atr  # noqa: E402
urlpatterns += [
    path("security/engine/state", atv.EngineStateView.as_view()),
    path("security/engine/enable", atv.EngineEnableView.as_view()),
    path("security/engine/disable", atv.EngineDisableView.as_view()),
    path("security/engine/settings", atv.EngineSettingsView.as_view()),
    path("security/engine/false-alarm", atv.FalseAlarmView.as_view()),
    path("security/engine/escalate", atv.EngineEscalateView.as_view()),  # antitheft2
    path("security/engine/ingest", atv.EngineIngestView.as_view()),
    path("security/engine/photo", atv.EnginePhotoView.as_view()),
    path("security/engine/timeline", atv.EngineTimelineView.as_view()),
    path("security/engine/watching", atv.EngineWatchingView.as_view()),
    path("security/engine/event/<int:pk>/photo-link", atv.EnginePhotoLinkView.as_view()),
    path("security/engine/event/<int:pk>/photo", atv.EnginePhotoBytesView.as_view()),
    # at100: remote switches (owner / trusted contact -> the protected phone)
    path("security/engine/command", atr.CommandView.as_view()),
    path("security/engine/commands", atr.CommandListView.as_view()),
    path("security/engine/command/<int:pk>/cancel", atr.CommandCancelView.as_view()),
]
# ---- /b6-antitheft ----

# ---- pay1 ---- payments: Google Play Billing + gateway (EPS), ONE
# entitlement service (core/payments/). RTDN + IPN are unauthenticated by
# DRF but verified inside (Pub/Sub OIDC/secret; gateway status API).
from . import views_pay1 as pay1  # noqa: E402
urlpatterns += [
    path("payments/config", pay1.PaymentsConfigView.as_view()),
    path("payments/state", pay1.PaymentsStateView.as_view()),
    path("payments/checkout", pay1.PaymentsCheckoutView.as_view()),
    path("payments/orders/<int:pk>", pay1.PaymentsOrderView.as_view()),
    path("payments/play/precheck", pay1.PlayPrecheckView.as_view()),
    path("payments/play/verify", pay1.PlayVerifyView.as_view()),
    path("payments/play/rtdn", pay1.PlayRtdnView.as_view()),
    path("payments/gateway/ipn", pay1.GatewayIpnView.as_view()),
    path("credits/state", pay1.CreditsStateView.as_view()),       # billing-v2
    path("credits/refunds", pay1.RefundListView.as_view()),       # billing-v2
]
# ---- /pay1 ----

# ---- md1 ---- My Circle E2E media blobs (ciphertext only; core/circle_blobs).
# PREPENDED so the literal circle/media/... paths always win.
from . import views_md1_media as md1  # noqa: E402
urlpatterns[:0] = [
    path("circle/media/limits", md1.MediaLimitsView.as_view()),
    path("circle/media/blobs", md1.MediaBlobsView.as_view()),
    path("circle/media/blobs/<str:ref>", md1.MediaBlobView.as_view()),
    path("circle/media/blobs/<str:ref>/finish",
         md1.MediaBlobFinishView.as_view()),
    path("circle/media/blobs/<str:ref>/url", md1.MediaBlobUrlView.as_view()),
    path("circle/media/dl/<str:ref>", md1.MediaBlobDownloadView.as_view()),
]
# ---- /md1 ----

# ---- mc-media2 ---- live location: in-place ciphertext update (sender only)
from . import views_mc_media2 as mc2  # noqa: E402
urlpatterns[:0] = [
    path("circle/live/<int:mid>", mc2.LiveLocationUpdateView.as_view()),
]
# ---- /mc-media2 ----

# ---- p1-bizagent ---- Business AI Agent (webhooks are public: signature = auth)
from . import views_bizagent as p1  # noqa: E402
from . import meta_deletion as _metadel  # noqa: E402
urlpatterns += [
    path("bizagent/webhook/meta", p1.webhook_meta),
    path("bizagent/webhook/whatsapp", p1.webhook_whatsapp),
    # bizauto: Meta App Review — Data Deletion Request Callback + status page
    path("bizagent/meta/data-deletion", _metadel.data_deletion),
    path("bizagent/meta/data-deletion/status", _metadel.data_deletion_status),
    path("bizagent/setup", p1.SetupView.as_view()),
    path("bizagent/settings", p1.SettingsView.as_view()),
    path("bizagent/channels", p1.ChannelsView.as_view()),
    path("bizagent/channels/<int:pk>/toggle", p1.ChannelToggleView.as_view()),
    path("bizagent/channels/<int:pk>/delete", p1.ChannelDeleteView.as_view()),
    path("bizagent/couriers/<str:courier>", p1.CourierKeysView.as_view()),
    path("bizagent/approvals", p1.ApprovalsView.as_view()),
    path("bizagent/approvals/<int:pk>/approve", p1.ApprovalApproveView.as_view()),
    path("bizagent/approvals/<int:pk>/reject", p1.ApprovalRejectView.as_view()),
    path("bizagent/threads", p1.ThreadsView.as_view()),
    path("bizagent/threads/<int:pk>", p1.ThreadDetailView.as_view()),
    path("bizagent/threads/<int:pk>/handover", p1.ThreadHandoverView.as_view()),
    path("bizagent/threads/<int:pk>/send", p1.ThreadSendView.as_view()),
    path("bizagent/threads/<int:pk>/template", p1.ThreadTemplateView.as_view()),
    path("bizagent/orders/<int:pk>/book", p1.OrderBookView.as_view()),
    path("bizagent/orders/<int:pk>/status", p1.OrderStatusView.as_view()),
    path("bizagent/orders/<int:pk>/cod", p1.OrderCodView.as_view()),     # bizsales-proof
    path("bizagent/reports", p1.ReportsView.as_view()),
    path("bizagent/plan", p1.PlanView.as_view()),
    path("bizagent/plan/trial", p1.PlanTrialView.as_view()),
    path("bizagent/plan/checkout", p1.PlanCheckoutView.as_view()),
]
# ---- g1-bizagent ---- advanced agent: per-chat toggle, FAQ, post links, report, widget
from . import views_bizagent_g1 as g1  # noqa: E402
urlpatterns += [
    path("bizagent/threads/<int:pk>/mode", g1.ThreadModeView.as_view()),
    path("bizagent/faqs", g1.FaqsView.as_view()),
    path("bizagent/faqs/learn", g1.FaqLearnView.as_view()),
    path("bizagent/faqs/<int:pk>", g1.FaqDetailView.as_view()),
    path("bizagent/faqs/<int:pk>/delete", g1.FaqDeleteView.as_view()),
    path("bizagent/unknown", g1.UnknownListView.as_view()),                     # bizagent-iso
    path("bizagent/unknown/<int:pk>/answer", g1.UnknownAnswerView.as_view()),
    path("bizagent/unknown/<int:pk>/ignore", g1.UnknownIgnoreView.as_view()),
    path("bizagent/post-links", g1.PostLinksView.as_view()),
    path("bizagent/post-links/<int:pk>/delete", g1.PostLinkDeleteView.as_view()),
    path("bizagent/agent-report", g1.AgentReportView.as_view()),
    path("bizagent/widget", g1.WidgetView.as_view()),
    path("bizagent/orders/<int:pk>/payment", g1.OrderPaymentView.as_view()),
    path("bizagent/chat.js", g1.widget_js),          # embeddable website chat script
    path("bizagent/widget/<str:key>/send", g1.widget_send),
    path("bizagent/widget/<str:key>/messages", g1.widget_messages),
]
# ---- biz-v2 ---- Business inbox, image draft orders, audit
from . import views_bizagent_v2 as bv2  # noqa: E402
urlpatterns += [
    path("bizagent/inbox", bv2.InboxView.as_view()),
    path("bizagent/threads/<int:pk>/read", bv2.ThreadReadView.as_view()),
    path("bizagent/threads/<int:pk>/quick-replies", bv2.QuickRepliesView.as_view()),  # sales2
    path("bizagent/orders/<int:pk>/confirm", bv2.DraftConfirmView.as_view()),
    path("bizagent/orders/<int:pk>/cancel", bv2.DraftCancelView.as_view()),
    path("bizagent/audit", bv2.AuditView.as_view()),
]
# ---- /p1-bizagent ----

# ---- p2-money ---- sponsors / app-open / offers / rewarded SSV / trial
from . import views_p2_money as p2m  # noqa: E402

urlpatterns += [
    path("ads/slot", p2m.AdsSlotView.as_view()),
    path("ads/sponsor/event", p2m.SponsorEventView.as_view()),
    path("ads/why", p2m.SponsorWhyView.as_view()),
    path("offers/prefs", p2m.OfferPrefsView.as_view()),
    path("offers/feed", p2m.OfferFeedView.as_view()),
    path("offers/brands", p2m.OfferBrandsView.as_view()),
    path("offers/brands/<int:pk>/mute", p2m.OfferBrandMuteView.as_view()),
    path("credits/rewarded/ticket", p2m.RewardTicketView.as_view()),
    path("credits/rewarded/ticket/<str:nonce>", p2m.RewardTicketStateView.as_view()),
    path("premium/offer", p2m.PremiumOfferView.as_view()),
    path("plans/trial/start", p2m.TrialStartView.as_view()),
]
# ---- /p2-money ----
# ---- p4-world ---- Unseen World: Today cards, web answers, jobs, hubs, MCQ.
from . import views_world as p4w  # noqa: E402
urlpatterns += [
    path("world/config", p4w.WorldConfigView.as_view()),
    path("world/prefs", p4w.WorldPrefsView.as_view()),
    path("world/today", p4w.WorldTodayView.as_view()),
    path("world/ask", p4w.WorldAskView.as_view()),
    path("world/jobs", p4w.WorldJobsView.as_view()),
    path("world/mcq", p4w.WorldMcqView.as_view()),
    path("world/hub/<str:hub>", p4w.WorldHubView.as_view()),
    path("official-info/<str:section>", p4w.OfficialInfoView.as_view()),  # p3guides
    path("world/hub/<str:hub>/ai", p4w.WorldHubAiView.as_view()),
]
# ---- /p4-world ----
# ---- cde-chat ---- order 6 D + E: shared chat theme + nicknames.
from . import views_cde as cde  # noqa: E402
urlpatterns += [
    path("circle/decor/member/<int:pk>", cde.DecorMemberView.as_view()),
    path("circle/decor/group/<int:pk>", cde.DecorGroupView.as_view()),
]
# ---- /cde-chat ----


# ---- p5-growth ---- invite-code referral, Founding seat, install ping
from . import views_p5_growth as p5g  # noqa: E402
urlpatterns += [
    path("growth/me", p5g.GrowthMeView.as_view()),
    path("growth/claim", p5g.GrowthClaimView.as_view()),
    path("growth/install", p5g.InstallPingView.as_view()),
]
# ---- /p5-growth ----

# ---- e-gaps ---- (owner order E: view-once media). PREPENDED so the literal
# path wins over the circle/messages/<pk>/<action> catch-all.
from . import views_e_gaps as egv  # noqa: E402
urlpatterns[:0] = [
    path("circle/messages/<int:pk>/view-once-open",
         egv.ViewOnceOpenView.as_view()),
    path("circle/groups/<int:pk>/organise", egv.GroupOrganiseView.as_view()),
]
# ---- /e-gaps ----

# ---- e2e-recover ---- (key recovery: peer-assisted history resend + PIN-
# sealed key-ring backup). PREPENDED so the literal paths win.
from . import views_e2e_recover as e2r  # noqa: E402
urlpatterns[:0] = [
    path("e2/backup", e2r.E2BackupView.as_view()),
    path("e2/backup/open", e2r.E2BackupOpenView.as_view()),
    path("circle/e2/resend", e2r.E2ResendPendingView.as_view()),
    path("circle/<int:pk>/e2/resend", e2r.E2ResendAskView.as_view()),
    path("circle/<int:pk>/e2/copies", e2r.E2CopiesView.as_view()),
]
# ---- /e2e-recover ----

# ---- e2e-groups ---- (peer-assisted re-share for group chats). PREPENDED
# so the literal paths win over circle/groups/<pk>/<slug:setting>.
from . import views_e2e_groups as e2g  # noqa: E402
urlpatterns[:0] = [
    path("circle/groups/<int:pk>/e2/resend", e2g.E2GroupResendAskView.as_view()),
    path("circle/groups/<int:pk>/e2/copies", e2g.E2GroupCopiesView.as_view()),
]
# ---- /e2e-groups ----

# ---- ring-everywhere ---- native delivered/ringing/decline ack (per-call
# HMAC, no account token) + never-delivered missed calls on reconnect.
# PREPENDED so the literal paths win over circle/calls/<int:call_id>.
from . import views_ring as ringv  # noqa: E402
urlpatterns[:0] = [
    path("circle/calls/<int:call_id>/ack", ringv.RingAckView.as_view()),
    path("circle/calls/missed_pending", ringv.MissedPendingView.as_view()),
]
# ---- /ring-everywhere ----

# ---- chat-actions ---- (owner 26 Oct: WhatsApp-style delete chat, clear
# keep-starred, default timer). PREPENDED so the literal paths win over the
# circle/groups/<pk>/<slug:setting> catch-all.
from . import chat_actions as chact  # noqa: E402
urlpatterns[:0] = [
    path("circle/<int:pk>/delete-chat", chact.ChatDeleteView.as_view()),
    path("circle/groups/<int:pk>/delete-chat",
         chact.GroupDeleteChatView.as_view()),
    path("circle/settings/default-timer", chact.DefaultTimerView.as_view()),
]
# ---- /chat-actions ----

# ---- feature-flags ---- per-user + per-flavour visible feature set.
from . import views_features as featv  # noqa: E402
urlpatterns += [
    path("features", featv.FeaturesView.as_view()),
]
# ---- /feature-flags ----

# ---- booking-bot ---- (big-week item I; flag booking_bot, default OFF)
from . import booking_views as bkv  # noqa: E402
urlpatterns += [
    path("booking/biz", bkv.BizPageView.as_view()),
    path("booking/biz/services", bkv.BizServicesView.as_view()),
    path("booking/biz/services/<int:pk>", bkv.BizServicesView.as_view()),
    path("booking/biz/staff", bkv.BizStaffView.as_view()),
    path("booking/biz/staff/<int:pk>", bkv.BizStaffView.as_view()),
    path("booking/biz/bookings", bkv.BizBookingsView.as_view()),
    path("booking/biz/bookings/<int:pk>", bkv.BizBookingView.as_view()),
    path("booking/biz/bookings/<int:pk>/action", bkv.BizBookingActionView.as_view()),
    path("booking/biz/slots", bkv.BizSlotsView.as_view()),
    path("booking/biz/blocks", bkv.BizBlocksView.as_view()),
    path("booking/p/<slug:slug>", bkv.PublicPageView.as_view()),
    path("booking/p/<slug:slug>/days", bkv.PublicDaysView.as_view()),
    path("booking/p/<slug:slug>/slots", bkv.PublicSlotsView.as_view()),
    path("booking/p/<slug:slug>/otp", bkv.PublicOtpView.as_view()),
    path("booking/p/<slug:slug>/book", bkv.PublicBookView.as_view()),
    path("booking/mine", bkv.MyBookingsView.as_view()),
    path("booking/mine/<int:pk>/action", bkv.MyBookingActionView.as_view()),
    path("booking/mine/<int:pk>/slots", bkv.MySlotsView.as_view()),
]
# ---- /booking-bot ----
# ---- retention1 ---- Retention automation (big-week H, flag retention_auto)
from . import views_retention as retv  # noqa: E402
urlpatterns += [
    path("retention", retv.OverviewView.as_view()),
    path("retention/settings", retv.SettingsView.as_view()),
    path("retention/automations", retv.AutomationsView.as_view()),
    path("retention/automations/<int:pk>", retv.AutomationDetailView.as_view()),
    path("retention/automations/<int:pk>/results", retv.ResultsView.as_view()),
    path("retention/preview", retv.PreviewView.as_view()),
    path("retention/customers", retv.CustomersView.as_view()),
    path("retention/customers/<int:pk>/birthday", retv.BirthdayView.as_view()),
    path("retention/stock-asks", retv.StockAsksView.as_view()),
    path("retention/stock-asks/<int:pk>", retv.StockAskDetailView.as_view()),
    path("retention/opt-outs", retv.OptOutsView.as_view()),
    path("retention/scores", retv.ScoresView.as_view()),
    path("retention/audit", retv.AuditView.as_view()),
    path("retention/inbox", retv.InboxView.as_view()),
    path("retention/inbox/<int:pk>/reply", retv.InboxReplyView.as_view()),
    path("retention/inbox/<int:pk>/stop", retv.InboxStopView.as_view()),
    path("retention/u/<str:token>", retv.PublicStopView.as_view()),
]
# ---- /retention1 ----

# ---- budget-remittance ---- (flag budget_remittance, default OFF)
from . import remittance_views as rmv  # noqa: E402
urlpatterns += [
    path("remit/overview", rmv.OverviewView.as_view()),
    path("remit/entries", rmv.EntriesView.as_view()),
    path("remit/entries/<int:pk>", rmv.EntryView.as_view()),
    path("remit/settings", rmv.SettingsView.as_view()),
    path("remit/plan", rmv.PlanView.as_view()),
    path("remit/spend", rmv.SpendView.as_view()),
    path("remit/goal", rmv.GoalView.as_view()),
    path("remit/goal/add", rmv.GoalAddView.as_view()),
    path("remit/bills", rmv.BillsView.as_view()),
    path("remit/bills/<int:bid>", rmv.BillView.as_view()),
    path("remit/bills/<int:bid>/paid", rmv.BillPaidView.as_view()),
    path("remit/report", rmv.ReportView.as_view()),
    path("remit/year", rmv.YearView.as_view()),
    path("remit/export", rmv.ExportView.as_view()),
    path("remit/delete-all", rmv.DeleteAllView.as_view()),
]
# ---- /budget-remittance ----

# ---- plans-v2 ---- the caller's tier / trial / CRM usage (gates live server-side)
from . import views_plans_v2 as pv2  # noqa: E402
urlpatterns += [
    path("plans/v2", pv2.PlansV2View.as_view()),
]

# ---- invite-join ---- short invite codes, passwordless join from a link.
# PREPENDED so the literal paths win over any circle/<...> catch-all.
from . import views_invite_join as ijv  # noqa: E402
urlpatterns[:0] = [
    path("circle/invite/code", ijv.InviteCodeCreateView.as_view()),
    path("circle/invite/sent", ijv.InviteSentView.as_view()),
    path("circle/invite/<int:pk>/resend", ijv.InviteResendView.as_view()),
    path("circle/invite/<int:pk>/revoke", ijv.InviteRevokeView.as_view()),
    path("invite/preview", ijv.InvitePreviewView.as_view()),
    path("invite/join", ijv.InviteJoinView.as_view()),
    path("invite/signup", ijv.InviteSignupView.as_view()),
    path("auth/set-password", ijv.SetPasswordView.as_view()),
    path("auth/password-state", ijv.PasswordStateView.as_view()),
]
# ---- /invite-join ----
# ---- agent-core ---- (flag agent_core, default OFF; AGENT_CORE_DESIGN_BN.md)
from .agentcore import views as acv  # noqa: E402
urlpatterns += [
    path("agent-core/tools", acv.ToolsView.as_view()),
    path("agent-core/goals", acv.GoalsView.as_view()),
    path("agent-core/runs", acv.RunsView.as_view()),
    path("agent-core/runs/<int:pk>", acv.RunView.as_view()),
    path("agent-core/runs/<int:pk>/cancel", acv.RunCancelView.as_view()),
    path("agent-core/runs/<int:pk>/feedback", acv.RunFeedbackView.as_view()),
    path("agent-core/approvals", acv.ApprovalsView.as_view()),
    path("agent-core/approvals/<int:pk>", acv.ApprovalView.as_view()),
    path("agent-core/biz-brief", acv.BizBriefView.as_view()),        # bizops
    path("agent-core/biz-brief/act", acv.BizActView.as_view()),      # bizops
]
# ---- /agent-core ----

# ---- agent-proactive ---- (WP-PROACTIVE; flag agent_core, default OFF)
from .agentcore import nudge_views as acn  # noqa: E402
urlpatterns += [
    path("agent-core/nudges", acn.NudgesView.as_view()),
    path("agent-core/nudges/<int:pk>/<str:action>", acn.NudgeActionView.as_view()),
    path("agent-core/nudge-prefs", acn.NudgePrefsView.as_view()),
    path("agent-core/brief", acn.BriefView.as_view()),
]
# ---- /agent-proactive ----

# ---- af-crisis ---- (AF-3 crisis handover; never flag-gated, free)
from .agentcore import crisis_views as acc  # noqa: E402
urlpatterns += [
    path("crisis/helplines", acc.CrisisHelplinesView.as_view()),
    path("crisis/family-alert", acc.CrisisFamilyAlertView.as_view()),
]
# ---- /af-crisis ----
# ---- agentmem ---- life-graph memory (WP-MEMORY; flag agent_core, default OFF)
from .agentcore import memory_views as acm  # noqa: E402
urlpatterns += [
    path("agent-core/memory", acm.MemoryListView.as_view()),
    path("agent-core/memory/export", acm.MemoryExportView.as_view()),
    path("agent-core/memory/prefs", acm.MemoryPrefsView.as_view()),
    path("agent-core/memory/delete-all", acm.MemoryDeleteAllView.as_view()),
    path("agent-core/memory/<int:pk>", acm.MemoryItemView.as_view()),
    path("agent-core/memory/<int:pk>/<str:action>", acm.MemoryActionView.as_view()),
]
# ---- /agentmem ----
# ---- probashi-plan ---- (flag probashi_plan, default OFF)
from . import views_probashi as pbv  # noqa: E402
urlpatterns += [
    path("probashi", pbv.OverviewView.as_view()),
    path("probashi/candidates", pbv.CandidatesView.as_view()),
    path("probashi/seats", pbv.SeatsView.as_view()),
    path("probashi/seats/<int:pk>/<str:action>", pbv.SeatActionView.as_view()),
    path("probashi/pool", pbv.PoolView.as_view()),
    path("probashi/family", pbv.FamilyView.as_view()),
    path("probashi/reports", pbv.ReportsView.as_view()),
    path("probashi/reports/<int:pk>/read", pbv.ReportReadView.as_view()),
]
# ---- /probashi-plan ----
# ---- kidswatch ---- (owner idea 2: kids GPS watch + School Mode; flag kids_watch, OFF)
from . import kidswatch_views as kwv  # noqa: E402
from . import chip_views as chipv  # noqa: E402  (chipbuy)
urlpatterns += [
    path("kids-watch/config", kwv.ConfigView.as_view()),
    path("kids-watch/watches", kwv.WatchListView.as_view()),
    # chipbuy: tracker chip (bag / shoe) on the vehicle tracker server
    path("kids-watch/chips", chipv.ChipListView.as_view()),
    path("kids-watch/chips/<int:pk>", chipv.ChipDetailView.as_view()),
    path("kids-watch/chips/<int:pk>/repair", chipv.ChipRepairView.as_view()),
    path("kids-watch/chips/<int:pk>/history", chipv.ChipHistoryView.as_view()),
    path("kids-watch/chips/<int:pk>/find", chipv.ChipFindView.as_view()),   # chipbuy2
    path("app/buy-links", chipv.BuyLinksView.as_view()),                    # chipbuy2
    path("kids-watch/watches/<int:pk>", kwv.WatchDetailView.as_view()),
    path("kids-watch/watches/<int:pk>/repair", kwv.WatchRepairView.as_view()),
    path("kids-watch/watches/<int:pk>/command", kwv.WatchCommandView.as_view()),
    path("kids-watch/watches/<int:pk>/history", kwv.WatchHistoryView.as_view()),
    path("kids-watch/watches/<int:pk>/voice", kwv.WatchVoiceView.as_view()),
    path("kids-watch/voice/<int:pk>/audio", kwv.VoiceAudioView.as_view()),
    path("kids-watch/voice/<int:pk>/transcript", kwv.VoiceTranscriptView.as_view()),
    path("kids-watch/voice/<int:pk>", kwv.VoiceDeleteView.as_view()),
    path("school-mode/places", kwv.PlacesView.as_view()),
    path("school-mode/people", kwv.PeopleView.as_view()),
    path("school-mode/plans", kwv.PlanListView.as_view()),
    path("school-mode/mine", kwv.MyPlansView.as_view()),
    path("school-mode/plans/<int:pk>", kwv.PlanDetailView.as_view()),
    path("school-mode/plans/<int:pk>/checkin", kwv.PlanCheckinView.as_view()),
    path("school-mode/plans/<int:pk>/events", kwv.PlanEventsView.as_view()),
    path("school-mode/plans/<int:pk>/events/clear", kwv.PlanEventsView.as_view()),
    path("school-mode/plans/<int:pk>/gate-snapshot", kwv.GateSnapshotView.as_view()),  # sjlive
    path("school-mode/plans/<int:pk>/kc-answer", kwv.KidsCornerAnswerView.as_view()),  # sjkids
    path("school-mode/plans/<int:pk>/<str:action>", kwv.PlanActionView.as_view()),
]
# ---- /kidswatch ----
# ---- missing ---- (owner 2 Nov: Missing person alert; flag missing_alert, OFF)
from . import missing_views as msv  # noqa: E402
urlpatterns += [
    path("missing-alerts", msv.ListCreateView.as_view()),
    path("missing-alerts/config", msv.ConfigView.as_view()),
    path("missing-alerts/nearby", msv.NearbyPrefView.as_view()),
    path("missing-alerts/where-i-am", msv.WhereIAmView.as_view()),
    path("missing-alerts/tips/<int:tid>", msv.ThreadView.as_view()),
    path("missing-alerts/<int:pk>", msv.DetailView.as_view()),
    path("missing-alerts/<int:pk>/found", msv.FoundView.as_view()),
    path("missing-alerts/<int:pk>/close", msv.CloseView.as_view()),
    path("missing-alerts/<int:pk>/renew", msv.RenewView.as_view()),
    path("missing-alerts/<int:pk>/gd", msv.GdView.as_view()),
    path("missing-alerts/<int:pk>/cosign", msv.CosignView.as_view()),
    path("missing-alerts/<int:pk>/safe", msv.SafeView.as_view()),
    path("missing-alerts/<int:pk>/report", msv.ReportView.as_view()),
    path("missing-alerts/<int:pk>/tips", msv.TipsView.as_view()),
]
# ---- /missing ----
# ---- circlea ---- (My Circle A1: Family/Others, link previews, guardians)
from . import views_circlea as cav  # noqa: E402
urlpatterns += [
    path("circle/<int:pk>/people-group", cav.CirclePeopleGroupView.as_view()),
    path("guardians/mine", cav.GuardiansMineView.as_view()),
    path("guardians/mine/<int:uid>/remove", cav.GuardianRemoveView.as_view()),
    path("guardians/children", cav.GuardianChildrenView.as_view()),
    path("links/preview", cav.LinkPreviewView.as_view()),
    path("links/check", cav.LinkCheckView.as_view()),
]
# ---- /circlea ----
# ---- guardian2 ---- (PART 6 two guardians: invite -> approve -> access)
from . import views_guardian2 as g2v  # noqa: E402
urlpatterns += [
    path("guardians/links", g2v.GuardianLinksView.as_view()),
    path("guardians/invites", g2v.GuardianInviteView.as_view()),
    path("guardians/join", g2v.GuardianJoinView.as_view()),
    path("guardians/links/<int:pk>/<str:action>", g2v.GuardianLinkActionView.as_view()),
    path("family/alerts/<int:pk>/responding", g2v.SosRespondingView.as_view()),
]
# ---- /guardian2 ----

# ---- blood ---- (owner 2 Nov: Blood donor panel; flag blood_donors, OFF)
from . import blood_views as bdv  # noqa: E402
urlpatterns += [
    path("blood-panel/config", bdv.ConfigView.as_view()),
    path("blood-panel/me", bdv.MeView.as_view()),
    path("blood-panel/me/donated", bdv.DonatedView.as_view()),
    path("blood-panel/me/verify", bdv.VerifyView.as_view()),
    path("blood-panel/donors", bdv.DonorsView.as_view()),
    path("blood-panel/donors/<int:pk>/message", bdv.DonorMessageView.as_view()),
    path("blood-panel/requests", bdv.RequestsView.as_view()),
    path("blood-panel/requests/<int:pk>", bdv.RequestDetailView.as_view()),
    path("blood-panel/requests/<int:pk>/respond", bdv.RespondView.as_view()),
    path("blood-panel/requests/<int:pk>/found", bdv.FoundView.as_view()),
    path("blood-panel/requests/<int:pk>/close", bdv.CloseView.as_view()),
    path("blood-panel/requests/<int:pk>/share", bdv.ShareAgreeView.as_view()),  # finish1
    path("blood-panel/requests/<int:pk>/report", bdv.ReportView.as_view()),
    path("blood-panel/threads", bdv.ThreadsView.as_view()),
    path("blood-panel/threads/<int:pk>", bdv.ThreadView.as_view()),
    path("blood-panel/threads/<int:pk>/block", bdv.ThreadBlockView.as_view()),
    path("blood-panel/threads/<int:pk>/circle", bdv.ThreadCircleView.as_view()),
    path("blood-panel/banks", bdv.BanksView.as_view()),
    path("blood-panel/saved", bdv.SavedView.as_view()),  # ownerfix
    path("blood-panel/saved/<int:pk>", bdv.SavedItemView.as_view()),
]
# ---- /blood ----

# ---- train ---- (owner priority C: Train Tracker; flag train_tracker, OFF)
from . import train_views as trv  # noqa: E402
from . import train_engine_views as tev  # noqa: E402  train-engine
urlpatterns += [
    path("train/config", trv.ConfigView.as_view()),
    # train-engine (Train Tracker V2): live engine API — core/train_engine_views.py
    path("train/ping", tev.PingView.as_view()),
    path("train/trip/stop", tev.TripStopView.as_view()),
    path("train/text", tev.ShareTextView.as_view()),
    path("train/share-text", tev.ShareTextView.as_view()),
    path("train/sms16318", tev.ShareTextView.as_view()),
    path("train/offline/meta", tev.OfflineMetaView.as_view()),
    path("train/offline/pack", tev.OfflinePackView.as_view()),
    path("train/points", tev.PointsView.as_view()),
    path("train/points/mine", tev.PointsMineView.as_view()),        # mock-01
    path("train/points/redeem", tev.PointsRedeemView.as_view()),    # mock-01
    path("train/<str:no>/trip", tev.TripOpenView.as_view()),
    path("train/<str:no>/now", tev.NowView.as_view()),
    path("train/<str:no>/checkin", tev.CheckinView.as_view()),
    path("train/<str:no>/onboard", tev.OnboardView.as_view()),
    # /train-engine
    path("train/search", trv.SearchView.as_view()),
    path("train/alarm/arrived", trv.AlarmArrivedView.as_view()),   # sjalarm
    path("train/trace", trv.TripTraceView.as_view()),              # sjalarm (owner-only)
    path("train/share/<int:pk>/fixes", trv.ShareFixesView.as_view()),
    path("train/share/<int:pk>/stop", trv.ShareStopView.as_view()),
    path("train/chat/msg/<int:pk>/<str:action>", trv.MessageActionView.as_view()),
    path("train/chat/request/<int:pk>/<str:action>", trv.RequestActView.as_view()),
    path("train/<str:no>/live", trv.LiveView.as_view()),
    path("train/<str:no>/share", trv.ShareStartView.as_view()),
    path("train/<str:no>/seat", trv.SeatView.as_view()),               # sjtrain
    path("train/<str:no>/chat", trv.ChatView.as_view()),
    path("train/<str:no>/chat/join", trv.ChatJoinView.as_view()),
    path("train/<str:no>/chat/leave", trv.ChatLeaveView.as_view()),
]
# ---- /train ----

# ---- kidaudio ---- (owner 2 Nov PART 1 b: child emergency audio; flag
# child_emergency_audio, OFF). Rules: core/kid_audio.py.
from . import kid_audio as _kid_audio  # noqa: E402
from . import kid_audio_views as kav  # noqa: E402
_kid_audio.register()   # server-side time limit rides the rt/events poll
urlpatterns += [
    path("kid-audio/config", kav.ConfigView.as_view()),
    path("kid-audio/consent", kav.ConsentView.as_view()),
    path("kid-audio/consent/<int:pk>/agree", kav.ConsentAgreeView.as_view()),
    path("kid-audio/consent/<int:pk>/revoke", kav.ConsentRevokeView.as_view()),
    path("kid-audio/listen", kav.ListenView.as_view()),
    path("kid-audio/pending", kav.PendingView.as_view()),
    path("kid-audio/sessions/<int:pk>/event", kav.SessionEventView.as_view()),
    path("kid-audio/log", kav.LogView.as_view()),
]
# ---- /kidaudio ----
# ---- channels (2 Nov) ---- communities: my list, invite link, join by code
from . import views_channels as chv  # noqa: E402
urlpatterns += [
    path("communities", chv.CommunitiesView.as_view()),
    path("communities/preview", chv.CommunityPreviewView.as_view()),
    path("communities/join", chv.CommunityJoinByCodeView.as_view()),
    path("community/<int:pk>/invite", chv.CommunityInviteView.as_view()),
]
# ---- /channels ----

# ---- pssec ---- Personal Secretary Today brief (flag ps_secretary)
from . import views_ps as psv  # noqa: E402
urlpatterns += [
    path("ps/today", psv.PsTodayView.as_view()),
]
# ---- /pssec ----

# ---- amarket ---- Assisto Market v1 (flag assisto_market, default OFF)
from . import views_market as mkv  # noqa: E402
urlpatterns += [
    path("market", mkv.OverviewView.as_view()),
    path("market/needs", mkv.NeedsView.as_view()),
    path("market/needs/<int:pk>", mkv.NeedDetailView.as_view()),
    path("market/needs/<int:pk>/<str:action>", mkv.NeedActView.as_view()),
    path("market/group", mkv.GroupFeedView.as_view()),
    path("market/sell", mkv.SellView.as_view()),
    path("market/seller", mkv.SellerApplyView.as_view()),
    path("market/invites", mkv.SellerInviteView.as_view()),   # bizai
    path("market/deals", mkv.DealsView.as_view()),
    path("market/deals/<int:pk>/act", mkv.DealActView.as_view()),
    path("market/deals/<int:pk>/chat", mkv.DealChatView.as_view()),
    path("market/report", mkv.ReportView.as_view()),
    path("market/block", mkv.BlockView.as_view()),
    # mock08-20: seller verification (4 steps; documents owner-review only)
    path("market/verify", mkv.SellerVerifyView.as_view()),
    path("market/verify/wallet/confirm", mkv.SellerVerifyWalletConfirmView.as_view()),
    path("market/verify/<str:step>", mkv.SellerVerifyStepView.as_view()),
]
# ---- /amarket ----
# ---- mktengine ---- Marketing Engine v1 (owner P3-D, flag marketing_engine)
from . import views_mktengine as mktv  # noqa: E402
urlpatterns += [
    path("mkt", mktv.OverviewView.as_view()),
    path("mkt/profile", mktv.ProfileView.as_view()),
    path("mkt/generate", mktv.GenerateView.as_view()),
    path("mkt/items/<str:item_id>", mktv.ItemView.as_view()),
    path("mkt/items/<str:item_id>/polish", mktv.PolishView.as_view()),
    path("mkt/items/<str:item_id>/activate", mktv.ActivateView.as_view()),
    path("mkt/items/<str:item_id>/publish", mktv.PublishView.as_view()),
]
# ---- /mktengine ----
# ---- adminsafe ---- Account status + appeals (Owner Admin safety, 3 Nov)
from . import views_safety as safev  # noqa: E402
urlpatterns += [
    path("account/standing", safev.AccountStandingView.as_view()),
    path("account/appeal", safev.AccountAppealView.as_view()),
    path("account/standing/blocked", safev.BlockedStandingView.as_view()),
    path("account/appeal/blocked", safev.BlockedAppealView.as_view()),
]
# ---- /adminsafe ----
# ---- p2career ---- CV Builder / Job Hunter / Mock interview (flag career_plus)
from . import views_career as careerv  # noqa: E402
urlpatterns += [
    path("career/status", careerv.CareerStatusView.as_view()),
    path("career/cv/prefill", careerv.CvPrefillView.as_view()),
    path("career/cv/ats", careerv.CvAtsView.as_view()),
    path("career/cv/pdf", careerv.CvPdfView.as_view()),
    path("career/cv/print-link", careerv.CvPrintLinkView.as_view()),
    path("career/cv/print/<str:token>", careerv.cv_print_page),
    path("career/cv/polish", careerv.CvPolishView.as_view()),
    path("career/jobs/search", careerv.JobSearchView.as_view()),
    path("career/jobs/sources/test", careerv.JobSourceTestView.as_view()),
    path("career/jobs/deadline", careerv.JobDeadlineView.as_view()),
    # mock07: job alerts (saved searches checked on a schedule -> push once)
    path("career/alerts", careerv.JobAlertsView.as_view()),
    path("career/alerts/prefs", careerv.JobAlertPrefsView.as_view()),
    path("career/alerts/<int:pk>", careerv.JobAlertView.as_view()),
    path("career/interview/roles", careerv.InterviewRolesView.as_view()),
    path("career/interview/roles/<slug:role>", careerv.InterviewRolesView.as_view()),
    path("career/interview/feedback", careerv.InterviewFeedbackView.as_view()),
]

# ---- p2food ---- Food photo -> calories (flag food_calories, default OFF)
from . import views_food as foodv  # noqa: E402
urlpatterns += [
    path("food/table", foodv.FoodTableView.as_view()),
]
# ---- /p2food ----

# ---- p2plan ---- Task manager sharing + quick-add, estimator templates,
# AI daily planner (flag ai_daily_planner, default OFF)
from . import views_p2plan as p2v  # noqa: E402
urlpatterns += [
    path("tasks/parse", p2v.TaskParseView.as_view()),
    path("tasks/shared", p2v.SharedListsView.as_view()),
    path("tasks/lists/<int:pid>", p2v.SharedListView.as_view()),
    path("tasks/lists/<int:pid>/tasks", p2v.SharedListTasksView.as_view()),
    path("tasks/lists/<int:pid>/tasks/<int:tid>", p2v.SharedListTaskView.as_view()),
    path("tasks/lists/<int:pid>/share", p2v.SharedListShareView.as_view()),
    path("tasks/lists/<int:pid>/unshare", p2v.SharedListUnshareView.as_view()),
    path("estimate/templates", p2v.EstimateTemplatesView.as_view()),
    path("estimate/templates/<slug:tid>", p2v.EstimateComputeView.as_view()),
    path("planner/today", p2v.PlannerTodayView.as_view()),
    path("planner/today/polish", p2v.PlannerPolishView.as_view()),
    path("planner/prefs", p2v.PlannerPrefsView.as_view()),
]
# ---- /p2plan ----

# ---- p2lang ---- IELTS practice inside Language Partner (flag language_packs)
from . import ielts_views as ieltsv  # noqa: E402
urlpatterns += [
    path("ielts/content", ieltsv.IeltsContentView.as_view()),
    path("ielts/writing/check", ieltsv.IeltsWritingCheckView.as_view()),
    path("ielts/speaking/check", ieltsv.IeltsSpeakingCheckView.as_view()),
    path("ielts/reading/grade", ieltsv.IeltsReadingGradeView.as_view()),
]
from . import learn_views as learnv  # noqa: E402
urlpatterns += [
    path("learn/catalog", learnv.LearnCatalogView.as_view()),
    path("learn/results", learnv.LearnResultsView.as_view()),
    path("learn/pack/<str:lang>", learnv.LearnPackView.as_view()),
    path("learn/<str:lang>/placement", learnv.LearnPlacementView.as_view()),
    path("learn/<str:lang>/mock", learnv.LearnMockView.as_view()),
    path("learn/<str:lang>/roleplay", learnv.LearnRoleplayView.as_view()),
]
# ---- /p2lang ----
# ---- learncert ---- Assisto Learning Certificate (flag learning_certificate)
from . import views_learncert as lcv  # noqa: E402
urlpatterns += [
    path("learn/certs", lcv.CertListView.as_view()),
    path("learn/certs/claim", lcv.CertClaimView.as_view()),
    path("learn/certs/revoke-code", lcv.CertRevokeCodeView.as_view()),
    path("learn/certs/<int:pk>", lcv.CertDetailView.as_view()),
    path("learn/certs/<int:pk>/pdf", lcv.CertPdfView.as_view()),
    path("learn/certs/<int:pk>/revoke", lcv.CertRevokeView.as_view()),
    path("learn/quran/complete", lcv.QuranCompleteView.as_view()),  # learnwire
]
# ---- /learncert ----
# ---- p3life ---- read-only trip/event share links + guest RSVP links
from . import views_lifeshare as lifesh  # noqa: E402
urlpatterns += [
    path("life/share", lifesh.LifeShareView.as_view()),
    path("life/share/revoke", lifesh.LifeShareRevokeView.as_view()),
]
# ---- /p3life ----
# ---- langkoja ---- phone-voice listening practice (Korean / Japanese packs)
from . import learn_listen_views as lkv  # noqa: E402
urlpatterns += [
    path("learn/<str:lang>/listening", lkv.LearnListeningView.as_view()),
    path("learn/<str:lang>/listening/grade", lkv.LearnListeningGradeView.as_view()),
]
# ---- /langkoja ----
# ---- safeplans ---- Safety plans, credits, rewarded unlocks (flag safe_plans)
from . import safe_plans_views as spv  # noqa: E402
urlpatterns += [
    path("safe-plans", spv.SafePlansView.as_view()),
    path("safe-plans/use", spv.SafePlansUseView.as_view()),
    path("safe-plans/child", spv.SafePlansChildView.as_view()),
    path("safe-plans/school/redeem", spv.SchoolRedeemView.as_view()),
    path("safe-plans/school/<str:code>/attendance", spv.SchoolAttendanceView.as_view()),
    path("safe-plans/school/<str:code>/broadcast", spv.SchoolBroadcastView.as_view()),
    path("safe-plans/school/<str:code>/bus", spv.SchoolBusView.as_view()),
]
# ---- /safeplans ----
# ---- carecall ---- Care Call (flag care_call): family care reminder call
from . import views_carecall as ccv  # noqa: E402
urlpatterns += [
    path("carecall", ccv.CareCallView.as_view()),
    path("carecall/people", ccv.CareCallPeopleView.as_view()),
    path("carecall/consent", ccv.CareCallConsentView.as_view()),
    path("carecall/quiet", ccv.CareCallQuietView.as_view()),
    path("carecall/ack", ccv.CareCallAckView.as_view()),
    path("carecall/acks", ccv.CareCallAcksView.as_view()),
    path("carecall/<int:pk>", ccv.CareCallItemView.as_view()),
    path("carecall/<int:pk>/delete", ccv.CareCallDeleteView.as_view()),
    path("carecall/<int:pk>/voice", ccv.CareCallVoiceView.as_view()),
]
# ---- /carecall ----

# ---- callmoney ---- After-call note: words -> draft reminder / note / due (never writes)
from . import callnote_views as cnv  # noqa: E402
urlpatterns += [
    path("callnote/understand", cnv.CallNoteUnderstandView.as_view()),
]
# ---- /callmoney ----

# ---- recovery ---- Account & security + account recovery (owner Part 8)
from . import views_account_security as acsec  # noqa: E402
urlpatterns += [
    path("account/security", acsec.AccountSecurityView.as_view()),
    path("account/security/password", acsec.ChangePasswordView.as_view()),
    path("account/security/devices/signout-others", acsec.DeviceSignOutOthersView.as_view()),
    path("account/security/devices/<str:sid>/signout", acsec.DeviceSignOutView.as_view()),
    path("account/security/nudge", acsec.NudgeView.as_view()),
    path("account/security/recovery/<int:pk>/cancel", acsec.OwnerCancelRecoveryView.as_view()),
    path("account/security/recovery/family/<int:pk>", acsec.FamilyDecideView.as_view()),
    path("auth/recovery/options", acsec.RecoveryOptionsView.as_view()),
    path("auth/recovery/support/start", acsec.SupportStartView.as_view()),
    path("auth/recovery/support/status", acsec.SupportStatusView.as_view()),
    path("auth/recovery/support/complete", acsec.SupportCompleteView.as_view()),
    path("account/not-me/<str:token>", acsec.NotMeView.as_view()),
]
# ---- /recovery ----
# ---- bizai ---- AI sales agent in the in-app shop chat + outcome card
from . import views_bizai as bzai  # noqa: E402
from . import views_offer_codes as ocv  # noqa: E402  mock08-20
from . import views_shop_offers as sov  # noqa: E402  shop-offers

from . import views_bizai_setup as bsv  # noqa: E402  sales-setup
urlpatterns += [
    path("bizai/shop-link", bzai.ShopLinkView.as_view()),
    path("bizai/outcomes", bzai.OutcomesView.as_view()),
    path("shopchat/mine", bzai.ShopChatMineView.as_view()),
    path("shopchat/<str:code>", bzai.ShopChatView.as_view()),
    path("shopchat/<str:code>/messages", bzai.ShopChatMessagesView.as_view()),
    path("shopchat/<str:code>/send", bzai.ShopChatSendView.as_view()),
    path("shopchat/<str:code>/person", bzai.ShopChatPersonView.as_view()),
    path("bizai/crm/segments", bzai.CrmSegmentsView.as_view()),
    path("bizai/crm/ladder", bzai.CrmLadderView.as_view()),
    path("bizai/crm/draft", bzai.CrmDraftView.as_view()),
    path("bizai/prochar", bzai.ProcharView.as_view()),
    path("bizai/prochar/tracked/<str:item_id>", bzai.ProcharTrackedView.as_view()),
    path("bizai/prochar/remind", bzai.ProcharRemindView.as_view()),  # gap-bizai
    # mock08-20: Prochar offer codes + honest order attribution
    # sales-setup (REMAINING_WORK new-2, mockup 81; switch sales_setup_interview)
    path("bizai/setup", bsv.SetupStateView.as_view()),
    path("bizai/setup/preview", bsv.SetupPreviewView.as_view()),
    path("bizai/setup/save", bsv.SetupSaveView.as_view()),
    path("bizai/offers", ocv.OffersView.as_view()),
    path("bizai/offers/check", ocv.OfferCheckView.as_view()),
    path("bizai/offers/apply-order", ocv.OfferApplyOrderView.as_view()),
    # shop-offers (REMAINING_WORK new-1, mockup 80; switch shop_offers_public)
    # — before the generic <pk>/<action> route below.
    path("bizai/offers/public", sov.MyShopOffersView.as_view()),
    path("bizai/offers/public/<int:pk>/stop", sov.StopShopOfferView.as_view()),
    path("bizai/offers/<int:pk>/public", sov.PublishShopOfferView.as_view()),
    path("offers/shops", sov.ShopOffersFeedView.as_view()),
    path("offers/shops/<int:pk>/report", sov.ShopOfferReportView.as_view()),
    path("bizai/offers/<int:pk>", ocv.OfferDetailView.as_view()),
    path("bizai/offers/<int:pk>/<str:action>", ocv.OfferActView.as_view()),
    path("bizai/daily", bzai.BizDailyView.as_view()),   # bizai2
    path("bizai/cctv/accuracy", bzai.CctvAccuracyView.as_view()),
    path("bizai/cctv/missed", bzai.CctvMissedView.as_view()),
    path("bizai/cctv/test", bzai.CctvTestView.as_view()),
    path("bizai/cctv/test/<int:pk>/<str:action>", bzai.CctvTestView.as_view()),
]
# ---- /bizai ----
# ---- quranview (lane 14): bilingual ayah view ----
from . import views_quranview as qvv  # noqa: E402

urlpatterns += [
    path("quran/meaning/<int:surah>", qvv.MeaningView.as_view()),
    path("quran/tafsir/<int:surah>/<int:ayah>", qvv.TafsirView.as_view()),
    path("quran/qf/<int:surah>/<int:ayah>", qvv.QfAyahView.as_view()),
    path("quran/reciters", qvv.RecitersView.as_view()),
]
# ---- cctvconnect (CCTV Guard V3 A1 brand clouds + B DVR health) ----
from . import cctv_connect_views as ccv  # noqa: E402
urlpatterns += [
    path("cctv/connect/providers", ccv.ProvidersView.as_view()),
    path("cctv/connect/oauth/callback", ccv.OAuthCallbackView.as_view()),
    path("cctv/connect/oauth/go", ccv.OAuthGoView.as_view()),
    path("cctv/connect/<str:pid>/link", ccv.LinkDeviceView.as_view()),
    path("cctv/connect/<str:pid>/oauth/start", ccv.OAuthStartView.as_view()),
    path("cctv/connect/links/<int:pk>", ccv.LinkRevokeView.as_view()),
    path("cctv/connect/links/<int:pk>/devices", ccv.LinkDevicesView.as_view()),
    path("cctv/connect/links/<int:pk>/import", ccv.LinkImportView.as_view()),
    path("cctv/connect/cameras/<int:pk>/stream", ccv.CameraStreamView.as_view()),
    path("cctv/connect/cameras/<int:pk>/recordings", ccv.CameraRecordingsView.as_view()),  # imou-rt
    path("cctv/health/sites/<int:pk>", ccv.SiteHealthView.as_view()),
    path("shop/gateway/dvr-health", ccv.GatewayHealthView.as_view()),
    path("cctv/dolynk/callback/<str:token>", ccv.DolynkCallbackView.as_view()),
    path("cctv/dolynk/arc/<str:token>", ccv.DolynkArcCallbackView.as_view()),  # dolynkreal
]
# ---- /cctvconnect ----
# ---- cctvroles ---- CCTV Guard V3 J (installer partners)
from . import cctv_partner_views as cpv  # noqa: E402
urlpatterns += [
    path("shop/sites/<int:pk>/installer", cpv.SiteInstallerView.as_view()),
    path("shop/installer/<int:pk>/end", cpv.InstallerEndView.as_view()),
    path("shop/partner/me", cpv.PartnerMeView.as_view()),
    path("shop/partner/apply", cpv.PartnerApplyView.as_view()),
    path("shop/partner/join", cpv.PartnerJoinView.as_view()),
]
# ---- cctvact ---- CCTV GUARD V3 D/E/F/G (owner 9 Nov 15:15): act from an
# alert, Tuya automations, closing report, POS webhook + CSV, sales match, ask
from . import cctv_act_views as cact3  # noqa: E402
urlpatterns += [
    path("shop/sites/<int:pk>/location", cact3.SiteLocationView.as_view()),
    path("shop/sites/<int:pk>/thana", cact3.SiteThanaView.as_view()),
    path("shop/events/<int:pk>/play", cact3.EventPlayView.as_view()),
    path("shop/device/warn-clip", cact3.DeviceWarnClipView.as_view()),
    path("shop/device/daily-stats", cact3.DeviceDailyStatsView.as_view()),
    path("shop/sites/<int:pk>/automations", cact3.AutomationsView.as_view()),
    path("shop/sites/<int:pk>/automations/link", cact3.AutomationsLinkView.as_view()),
    path("shop/sites/<int:pk>/automations/test", cact3.AutomationsTestView.as_view()),
    path("shop/sites/<int:pk>/automations/lock", cact3.AutomationsLockView.as_view()),
    path("shop/sites/<int:pk>/closing-report", cact3.ClosingReportView.as_view()),
    path("shop/sites/<int:pk>/pos-key", cact3.PosKeyView.as_view()),
    path("shop/pos/webhook", cact3.PosWebhookView.as_view()),
    path("shop/sites/<int:pk>/pos-csv", cact3.PosCsvView.as_view()),
    path("shop/sites/<int:pk>/sales-match", cact3.SalesMatchView.as_view()),
    path("shop/sites/<int:pk>/ask", cact3.AskView.as_view()),
]
# ---- /cctvact ----
# ---- quranpron ---- rule-based Bangla pronunciation (no AI), under review
from . import views_quranpron as qpron  # noqa: E402
urlpatterns += [
    path("quran/pron/<int:surah>", qpron.QuranPronView.as_view()),
]
# ---- /quranpron ----
# ---- lpcore ---- Language Partner V2 (owner_actions/LANGUAGE_PARTNER_API.md)
from . import lp_views as lpv  # noqa: E402
urlpatterns += [
    path("lp/mocks", lpv.LpMocksView.as_view()),
    path("lp/mocks/<str:mid>", lpv.LpMockView.as_view()),
    path("lp/mocks/<str:mid>/mark", lpv.LpMarkView.as_view()),
    path("lp/mocks/<str:mid>/finish", lpv.LpFinishView.as_view()),
    path("lp/weak/practice", lpv.LpWeakPracticeView.as_view()),
    path("lp/practice/mark", lpv.LpPracticeMarkView.as_view()),
    path("lp/score/writing", lpv.LpScoreWritingView.as_view()),
    path("lp/score/speaking", lpv.LpScoreSpeakingView.as_view()),
    path("lp/score/price", lpv.LpScorePriceView.as_view()),
    path("lp/gates", lpv.LpGatesView.as_view()),
    path("lp/ads/ticket", lpv.LpAdTicketView.as_view()),
    path("lp/content/version", lpv.LpContentVersionView.as_view()),
    path("lp/content/<str:kind>", lpv.LpContentView.as_view()),
    path("lp/life/roleplay", lpv.LpRoleplayView.as_view()),
    path("lp/companion/books", lpv.LpCompanionBooksView.as_view()),
    path("lp/companion/mark", lpv.LpCompanionMarkView.as_view()),
    path("lp/companion/sheets", lpv.LpCompanionSheetsView.as_view()),
    path("lp/certificate/<int:pk>", lpv.LpCertificateView.as_view()),
]
# ---- /lpcore ----
# ---- lpteach ---- teaching engine (owner 24 Dec inbox 004 C + 006; API.md §11)
from . import lp_teach_views as ltv  # noqa: E402
urlpatterns += [
    path("lp/teach/catalog", ltv.LtCatalogView.as_view()),
    path("lp/teach/path/<str:lang>/<str:level>", ltv.LtPathView.as_view()),
    path("lp/teach/lesson/<str:lesson_id>", ltv.LtLessonView.as_view()),
    path("lp/teach/card", ltv.LtCardView.as_view()),
    path("lp/teach/exercise", ltv.LtExerciseView.as_view()),
    path("lp/teach/exercise/retry", ltv.LtRetryView.as_view()),
    path("lp/teach/task", ltv.LtTaskView.as_view()),
    path("lp/teach/review/<str:lang>", ltv.LtReviewView.as_view()),
    path("lp/teach/mistakes/<str:lang>", ltv.LtMistakesView.as_view()),
    path("lp/teach/summary/<str:lang>", ltv.LtSummaryView.as_view()),
    path("lp/teach/goal/<str:lang>", ltv.LtGoalView.as_view()),
    path("lp/teach/test/<str:unit_id>/start", ltv.LtTestStartView.as_view()),
    path("lp/teach/test/<int:pk>/submit", ltv.LtTestSubmitView.as_view()),
    path("lp/teach/exam/<str:exam_id>", ltv.LtExamView.as_view()),
    path("lp/teach/exam/<str:exam_id>/start", ltv.LtExamStartView.as_view()),
    path("lp/teach/exam-attempt/<int:pk>/submit", ltv.LtExamSubmitView.as_view()),
]
# ---- /lpteach ----

# ---- buyinside ---- plan recommendation from real usage + purchase origins
from . import views_buyinside as buyv  # noqa: E402
urlpatterns += [
    path("plans/recommend", buyv.PlanRecommendView.as_view()),
    path("owner/buy-origins", buyv.BuyOriginsView.as_view()),
]
# ---- messv2 ---- Mess and bachelor V2 (shared mess, owner order 10 Nov)
from . import views_mess as messv  # noqa: E402

urlpatterns += [
    path("mess/v2", messv.MessListView.as_view()),
    path("mess/v2/import-legacy", messv.MessImportLegacyView.as_view()),
    path("mess/v2/by-group/<int:gid>", messv.MessByGroupView.as_view()),
    path("mess/v2/<int:pk>", messv.MessDetailView.as_view()),
    path("mess/v2/<int:pk>/edit", messv.MessEditView.as_view()),
    path("mess/v2/<int:pk>/circle-pick", messv.MessCirclePickView.as_view()),
    path("mess/v2/<int:pk>/members", messv.MessMembersView.as_view()),
    path("mess/v2/<int:pk>/members/<int:mid>", messv.MessMemberActionView.as_view()),
    path("mess/v2/<int:pk>/meals", messv.MessMealsView.as_view()),
    path("mess/v2/<int:pk>/meals/off", messv.MessMealsOffView.as_view()),
    path("mess/v2/<int:pk>/entries", messv.MessEntriesView.as_view()),
    path("mess/v2/<int:pk>/entries/<int:eid>", messv.MessEntryActionView.as_view()),
    path("mess/v2/<int:pk>/close", messv.MessCloseMonthView.as_view()),
    path("mess/v2/<int:pk>/remind", messv.MessRemindView.as_view()),
    path("mess/v2/<int:pk>/history", messv.MessHistoryView.as_view()),
    path("mess/v2/<int:pk>/report", messv.MessReportView.as_view()),
    path("mess/v2/<int:pk>/close-mess", messv.MessCloseMessView.as_view()),
]
# ---- /messv2 ----
# ---- ai-reply-core (owner 17 Nov): AI reply (My Circle modes + lane-2 notification suggestions) ----
from . import views_ai_reply as aireply  # noqa: E402

urlpatterns += [
    path("ai/reply/suggest", aireply.AiReplySuggestView.as_view()),
    path("ai/reply/auto", aireply.AiReplyAutoView.as_view()),
    path("ai/reply/notif-state", aireply.AiReplyNotifStateView.as_view()),
    path("ai/reply/notif-token", aireply.AiReplyNotifTokenView.as_view()),
    path("ai/reply/settings/<str:kind>/<int:pk>", aireply.AiReplySettingsView.as_view()),
    path("ai/reply/style", aireply.AiReplyStyleView.as_view()),
    path("ai/reply/style/learn", aireply.AiReplyStyleLearnView.as_view()),
    path("ai/reply/held", aireply.AiReplyHeldView.as_view()),
    path("ai/reply/held/<int:pk>/seen", aireply.AiReplyHeldSeenView.as_view()),
]
# ---- /ai-reply-core ----

# ---- halaladz ---- HalalAdz link / support (core/views_halaladz.py). The
# HalalAdz -> Assisto notify webhook is mounted at the ROOT path
# /api/integrations/halaladz/notify (assisto_backend/urls.py), not under v1.
from . import views_halaladz as hzv  # noqa: E402
urlpatterns += [
    path("halaladz/status", hzv.HalalAdzStatusView.as_view()),
    path("halaladz/link", hzv.HalalAdzLinkView.as_view()),
    path("halaladz/unlink", hzv.HalalAdzUnlinkView.as_view()),
    path("halaladz/support", hzv.HalalAdzSupportView.as_view()),
    path("halaladz/owner/inbox", hzv.HalalAdzOwnerInboxView.as_view()),
    path("halaladz/owner/thread/<int:pk>", hzv.HalalAdzOwnerThreadView.as_view()),
    path("halaladz/owner/thread/<int:pk>/reply", hzv.HalalAdzOwnerReplyView.as_view()),
    path("halaladz/owner/thread/<int:pk>/resolve",
         hzv.HalalAdzOwnerResolveView.as_view()),
]
# ---- /halaladz ----
# ---- hzteam ---- managed official profile (account switch) + bot status
from . import views_managed as mgv  # noqa: E402
urlpatterns += [
    path("managed/profiles", mgv.ManagedProfilesView.as_view()),
    path("managed/switch", mgv.ManagedSwitchView.as_view()),
    path("managed/back", mgv.ManagedBackView.as_view()),
    path("owner/managed-managers", mgv.OwnerManagedManagersView.as_view()),
    path("owner/managed-managers/<int:pk>/remove",
         mgv.OwnerManagedManagerRemoveView.as_view()),
]
# ---- /hzteam ----

# ---- circle-extras ---- (row 50: link a second phone by QR + key-ring
# handover; core/device_link.py). PREPENDED so the literal paths win.
from . import views_device_link as dlv  # noqa: E402
urlpatterns[:0] = [
    path("e2/link/start", dlv.LinkStartView.as_view()),
    path("e2/link/status", dlv.LinkStatusView.as_view()),
    path("e2/link/approve", dlv.LinkApproveView.as_view()),
    path("e2/link/claim", dlv.LinkClaimView.as_view()),
    path("e2/link/poll", dlv.LinkPollView.as_view()),
]
# ---- /circle-extras ----

# ---- share ---- Assisto Share cards + VIP (core/views_share.py,
# docs/share_contract.md). The webhook is /api/integrations/share/<channel>.
from . import views_share as shv  # noqa: E402
urlpatterns += [
    path("share/home", shv.ShareHomeView.as_view()),
    path("share/join", shv.ShareJoinView.as_view()),
    path("share/vip", shv.ShareVipView.as_view()),
    path("share/vip/buy", shv.ShareVipBuyView.as_view()),
    path("share/cards/<int:pk>", shv.ShareCardView.as_view()),
    path("share/cards/<int:pk>/act", shv.ShareCardActView.as_view()),
    path("share/cards/<int:pk>/image", shv.ShareCardImageView.as_view()),
]
# ---- /share ----

# mock-01 (owner mockup 01_travel_shared): a trip plan edited together
from . import travel_shared as tsh  # noqa: E402
urlpatterns += [
    path("travel/shared", tsh.SharedTripListView.as_view()),
    path("travel/shared/<int:pk>", tsh.SharedTripView.as_view()),
    path("travel/shared/<int:pk>/members", tsh.SharedTripMembersView.as_view()),
    path("travel/shared/<int:pk>/leave", tsh.SharedTripLeaveView.as_view()),
    path("travel/shared/<int:pk>/items", tsh.SharedTripItemsView.as_view()),
    path("travel/shared/<int:pk>/items/<int:iid>", tsh.SharedTripItemView.as_view()),
    path("travel/shared/<int:pk>/items/<int:iid>/delete", tsh.SharedTripItemView.as_view()),
    path("travel/shared/<int:pk>/costs", tsh.SharedTripCostsView.as_view()),
    path("travel/shared/<int:pk>/costs/<int:cid>/delete", tsh.SharedTripCostDeleteView.as_view()),
    path("travel/shared/<int:pk>/changes/<int:chid>/<str:what>",
         tsh.SharedTripChangeView.as_view()),
]

# ---- farm-listing ---- REMAINING_WORK new-6 part 3 (mockup 83; switch farmer_listing)
from . import views_farm_listing as farml  # noqa: E402
urlpatterns += [
    path("farm/listings", farml.FarmListingsView.as_view()),
    path("farm/listings/mine", farml.FarmMyListingsView.as_view()),
    path("farm/listings/<int:pk>/<str:action>", farml.FarmListingActView.as_view()),
    path("farm/requests", farml.FarmRequestsView.as_view()),
    path("farm/meta", farml.FarmMetaView.as_view()),
    path("farm/feed", farml.FarmFeedView.as_view()),
    path("farm/requests/<int:pk>/<str:action>", farml.FarmRequestActView.as_view()),
]
# ---- /farm-listing ----

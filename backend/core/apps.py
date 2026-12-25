from django.apps import AppConfig


class CoreConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'core'

    def ready(self):
        # publicurl: system check + a loud log when the production public
        # base is not https / points at this server (core/public_url.py)
        from . import public_url
        public_url.log_at_start()
        # c1-contacts: canonical User.phone + UserPhoneHash sync.
        from . import signals_c1_phone
        signals_c1_phone.connect()
        # b2-badges: badges.update realtime events (new message / notif).
        from . import b2_badges
        b2_badges.connect()
        # md1: deleting a CircleMediaBlob row (purge, delete-for-everyone,
        # account deletion cascade) removes its ciphertext file.
        from . import circle_blobs
        circle_blobs.connect()
        # remhbud: a phone notification when a new expense crosses 80 % /
        # 100 % of a budget category (crossing only; quiet hours; capped).
        from . import budget_push
        budget_push.connect()
        # mock08-20: deleting a Market seller document (seller's request,
        # 90-day purge row delete, account deletion cascade) removes its
        # encrypted files.
        from . import market_verify
        market_verify.connect()
        # quranshikhi (perf2gb s14c): validate + index the course files once at
        # server start, in the background, so the first lesson a learner opens
        # does not wait for it (never in tests / one-off management commands).
        from .logic import lp_course
        lp_course.warm_in_background()

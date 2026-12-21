"""Test-only helper (owner-admin-checks): fill EVERY core/crm model with two
synthetic rows — a "zero" row (defaults, 0, empty, False) and an "edge" row
(huge numbers, long Bangla text, a Dhaka-midnight-boundary timestamp) — so the
owner panel can be swept against realistic-but-hostile data. Never used by
production code; all values are synthetic (no real user data)."""
import datetime as _dt
import decimal
import uuid

from django.apps import apps
from django.db import models, transaction
from django.utils import timezone

BN = "বাংলা পরীক্ষা ০১২৩৪৫৬৭৮৯ — ঢাকা, চট্টগ্রাম; বিকাশ/নগদ “উদ্ধৃতি” <b>&amp;</b> "
# 18:30 UTC = 00:30 Asia/Dhaka of the next day: catches UTC-vs-Dhaka date bugs.
EDGE_TS = _dt.datetime(2026, 12, 1, 18, 30, tzinfo=_dt.timezone.utc)


def _int_max(f):
    if isinstance(f, (models.SmallIntegerField, models.PositiveSmallIntegerField)):
        return 32000
    if isinstance(f, (models.BigIntegerField, models.PositiveBigIntegerField)):
        return 9_000_000_000_000
    return 2_000_000_000


def _value(f, edge, n):
    if f.choices:
        vals = [c[0] for c in f.flatchoices]
        return vals[-1] if edge else vals[0]
    if not edge and f.has_default():
        return f.get_default()
    if isinstance(f, models.BooleanField):
        return bool(edge)
    if isinstance(f, models.DecimalField):
        if not edge:
            return decimal.Decimal(0)
        whole = f.max_digits - f.decimal_places
        return decimal.Decimal("9" * max(whole, 1)) if whole > 0 else decimal.Decimal("0.5")
    if isinstance(f, models.FloatField):
        return 1e12 if edge else 0.0
    if isinstance(f, models.IntegerField):   # all int types incl. positive/big/small
        return _int_max(f) if edge else 0
    if isinstance(f, models.DurationField):
        return _dt.timedelta(days=400) if edge else _dt.timedelta(0)
    if isinstance(f, models.DateTimeField):
        return EDGE_TS if edge else timezone.now()
    if isinstance(f, models.DateField):
        return _dt.date(2026, 12, 2) if edge else timezone.localdate()
    if isinstance(f, models.TimeField):
        return _dt.time(23, 59) if edge else _dt.time(0, 0)
    if isinstance(f, models.UUIDField):
        return uuid.uuid4()
    if isinstance(f, models.JSONField):
        return f.get_default() if f.has_default() else {}
    if isinstance(f, models.EmailField):
        return "fuzz%d@example.com" % n
    if isinstance(f, models.URLField):
        return "https://example.com/fuzz/%d" % n
    if isinstance(f, models.GenericIPAddressField):
        return "127.0.0.1"
    if isinstance(f, (models.FileField,)):
        return ""
    if isinstance(f, models.SlugField):
        return ("fuzz-%d" % n)[: f.max_length or 50]
    if isinstance(f, (models.CharField, models.TextField)):
        name = f.name.lower()
        if "phone" in name or name in ("msisdn", "mobile"):
            s = "0171%07d" % (n % 10_000_000)
        elif not edge:
            s = ("z%d" % n) if (not f.blank or f.unique) else ""
        else:
            s = ("%d " % n) + BN * 40
        ml = f.max_length
        return s[:ml] if ml else s
    if isinstance(f, models.BinaryField):
        return b""
    return None


def seed_all(app_labels=("core", "crm"), skip=()):
    """Create up to two rows per model; returns {model_label: [pks]}. Models
    whose required FKs can't be satisfied yet are retried over a few passes."""
    created = {}
    todo = [m for a in app_labels for m in apps.get_app_config(a).get_models()
            if not m._meta.abstract and not m._meta.proxy
            and m._meta.label not in skip]
    n = 1000
    for _pass in range(4):
        later = []
        for m in todo:
            ok_any = False
            for edge in (False, True):
                n += 1
                kw = {}
                missing = False
                for f in m._meta.concrete_fields:
                    if f.primary_key and (f.auto_created or isinstance(f, models.AutoField)
                                          or isinstance(f, models.BigAutoField)):
                        continue
                    if isinstance(f, (models.ForeignKey, models.OneToOneField)):
                        rel = f.related_model
                        qs = rel._default_manager.all()
                        if isinstance(f, models.OneToOneField):
                            used = set(m._default_manager.values_list(f.attname, flat=True))
                            obj = qs.exclude(pk__in=used).order_by("-pk").first()
                        else:
                            obj = qs.order_by("-pk" if edge else "pk").first()
                        if obj is None:
                            if f.null:
                                continue
                            missing = True
                            break
                        if f.null and not edge:
                            continue   # zero row: optional relations missing
                        kw[f.name] = obj
                        continue
                    if getattr(f, "auto_now", False) or getattr(f, "auto_now_add", False):
                        continue
                    if f.null and not edge:
                        kw[f.name] = None
                        continue
                    v = _value(f, edge, n)
                    if v is None and not f.null:
                        if f.has_default():
                            continue
                        missing = True
                        break
                    kw[f.name] = v
                if missing:
                    continue
                try:
                    with transaction.atomic():
                        obj = m._default_manager.create(**kw)
                    created.setdefault(m._meta.label, []).append(obj.pk)
                    ok_any = True
                except Exception:
                    pass
            if not ok_any and m._meta.label not in created:
                later.append(m)
        todo = later
        if not todo:
            break
    return created

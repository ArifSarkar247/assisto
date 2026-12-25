"""netswitch — a safety request re-sent after a network switch never rings
the family twice: the app re-sends an SOS caught in flight with the SAME
client id (app/lib/offline/net_switch.dart safetyRetry), and the server
answers the repeat as a duplicate. Proven for both SOS paths: the family
SOS (/family/sos) and the Safe Journey SOS (/journey/sos, which now carries
the press id too)."""
from core.models import FamilyAlertDelivery
from core.tests_family100 import Base, V


class NetSwitchSosTests(Base):
    def test_journey_sos_retry_with_same_client_id_rings_once(self):
        for _ in range(3):  # the first try + two re-sends after switches
            r = self.ca.post("%s/journey/sos" % V,
                             {"lat": 23.75, "lng": 90.39, "client_id": "j-press-1"},
                             format="json")
            self.assertEqual(r.status_code, 200)
        self.assertEqual(len(self.spy.calls), 2)          # Mother + Brother, once
        self.assertEqual(FamilyAlertDelivery.objects.count(), 2)
        # a NEW press is a new event
        self.ca.post("%s/journey/sos" % V, {"client_id": "j-press-2"}, format="json")
        self.assertEqual(len(self.spy.calls), 4)

    def test_family_sos_late_old_try_after_the_new_one_is_a_duplicate(self):
        r1 = self.ca.post("%s/family/sos" % V, {"client_id": "press-x"}, format="json")
        r2 = self.ca.post("%s/family/sos" % V, {"client_id": "press-x"}, format="json")
        self.assertEqual(r1.json()["recipients"], 2)
        self.assertEqual(r2.json()["duplicate"], 2)
        self.assertEqual(len(self.spy.calls), 2)

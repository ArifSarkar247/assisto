"""moneybar: GET /prices/official — TCB's official Dhaka retail price list
(core.tcb_prices). Read-only, the same for every signed-in user. Never
invents a price: {connected: false} until the daily fetch has stored a list.

vision-8: prices the OWNER entered in Owner Admin (TCB / DAM, CSV paste —
core.official_prices) come first, each with its source + date + stale; with
no owner rows the response is exactly the old one. Read-only for users: GET
only (POST/PUT/DELETE -> 405)."""
from rest_framework.response import Response
from rest_framework.views import APIView

from . import official_prices, tcb_prices


class OfficialPricesView(APIView):
    def get(self, request):
        return Response(official_prices.merged_view(tcb_prices.public_view()))

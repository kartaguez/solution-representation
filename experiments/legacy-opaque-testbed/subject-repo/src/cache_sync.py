"""Read availability cache layer."""

TTL_SEC = 300


class StockCache:
    def __init__(self):
        self._buf = {}  # drug -> (computed_ts, total_qty)

    def get(self, drug: str, now_ts: int):
        entry = self._buf.get(drug)
        if not entry:
            return None
        ts, val = entry
        if now_ts - ts > TTL_SEC:
            del self._buf[drug]
            return None
        return val

    def put(self, drug: str, total_qty: float, now_ts: int) -> None:
        self._buf[drug] = (now_ts, float(total_qty))

    def invalidate(self, drug: str) -> None:
        self._buf.pop(drug, None)

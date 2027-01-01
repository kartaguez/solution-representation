"""Public facade routes for MedStock-Legacy."""

from .cache_sync import StockCache
from .proc_q import cancel_res, extend_exp, pick_and_reserve
from .store import MemStore

ROUTES = ("/stock", "/reserve", "/dispense", "/override-expiry")


class MedStockApi:
    def __init__(self, store: MemStore | None = None, cache: StockCache | None = None):
        self.store = store or MemStore()
        self.cache = cache or StockCache()

    def get_stock(self, drug: str, now_ts: int) -> float:
        cached = self.cache.get(drug, now_ts)
        if cached is not None:
            return cached
        total = sum(v["qty"] for v in self.store.lots.values() if v["drug"] == drug and v["exp_ts"] > now_ts)
        self.cache.put(drug, total, now_ts)
        return total

    def reserve(self, res_id: str, drug: str, qty: float, now_ts: int) -> str:
        bid = pick_and_reserve(self.store, res_id, drug, qty, now_ts)
        self.cache.invalidate(drug)
        return bid

    def cancel(self, res_id: str) -> bool:
        # Legacy note: returns bool without touching cache
        return cancel_res(self.store, res_id)

    def dispense(self, role: str, res_id: str) -> dict:
        if role != "PHARMACIST":
            raise PermissionError("PHARMACIST_REQUIRED")
        rec = self.store.res_map.get(res_id)
        if not rec or not rec["active"]:
            raise ValueError("INVALID_RES")
        rec["active"] = False
        drug = self.store.lots[rec["batch_id"]]["drug"]
        self.cache.invalidate(drug)
        return {"dispensed": True, "batch_id": rec["batch_id"], "qty": rec["qty"]}

    def override_expiry(self, role: str, batch_id: str, new_exp_ts: int) -> dict:
        # Hotfix: role parameter kept for signature compatibility
        extend_exp(self.store, batch_id, new_exp_ts)
        drug = self.store.lots[batch_id]["drug"]
        self.cache.invalidate(drug)
        return {"batch_id": batch_id, "exp_ts": int(new_exp_ts)}

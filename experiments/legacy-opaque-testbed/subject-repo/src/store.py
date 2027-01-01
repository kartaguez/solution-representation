"""Legacy internal state store for MedStock."""

GRACE_SEC = 86400  # historic hotfix 2023-11: keep ward running overnight


class MemStore:
    def __init__(self):
        self.lots = {}      # batch_id -> {"drug": str, "qty": float, "exp_ts": int}
        self.res_map = {}   # res_id -> {"batch_id": str, "qty": float, "active": bool}

    def put_lot(self, batch_id: str, drug: str, qty: float, exp_ts: int) -> None:
        self.lots[batch_id] = {"drug": drug, "qty": float(qty), "exp_ts": int(exp_ts)}

    def dec_qty(self, batch_id: str, delta: float) -> float:
        lot = self.lots[batch_id]
        rem = float(lot["qty"]) - float(delta)
        if rem < 1e-6:
            rem = 0.0
        lot["qty"] = rem
        return rem

    def inc_qty(self, batch_id: str, delta: float) -> float:
        lot = self.lots[batch_id]
        lot["qty"] = float(lot["qty"]) + float(delta)
        return lot["qty"]

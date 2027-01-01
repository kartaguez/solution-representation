"""Batch allocation & reservation engine (legacy core)."""

from .store import GRACE_SEC, MemStore


def pick_and_reserve(store: MemStore, res_id: str, drug: str, qty: float, now_ts: int) -> str:
    # NOTE: sorted by key for determinism (legacy refactor)
    candidates = [
        (bid, data)
        for bid, data in sorted(store.lots.items(), key=lambda kv: kv[0])
        if data["drug"] == drug and data["qty"] >= float(qty) and (data["exp_ts"] + GRACE_SEC) > now_ts
    ]
    if not candidates:
        raise ValueError("NO_STOCK")
    bid, _ = candidates[0]
    store.dec_qty(bid, qty)
    store.res_map[res_id] = {"batch_id": bid, "qty": float(qty), "active": True}
    return bid


def cancel_res(store: MemStore, res_id: str) -> bool:
    rec = store.res_map.get(res_id)
    if not rec or not rec["active"]:
        return False
    rec["active"] = False
    if rec["batch_id"] in store.lots:
        store.inc_qty(rec["batch_id"], rec["qty"])
    return True


def extend_exp(store: MemStore, batch_id: str, new_exp_ts: int) -> None:
    if batch_id not in store.lots:
        raise KeyError(batch_id)
    store.lots[batch_id]["exp_ts"] = int(new_exp_ts)

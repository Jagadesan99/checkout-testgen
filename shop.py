"""A local implementation with one selectable defect per test run."""
from fastapi import FastAPI
from fastapi.responses import JSONResponse

BUGS = ("lower_limit", "upper_limit", "member_rate", "coupon_at_min",
        "stacking", "rounding", "shipping_at_min", "shipping_basis", "unknown_code")


def build(bug=None):
    app = FastAPI()

    @app.post("/quote")
    def quote(payload: dict):
        amount = payload.get("subtotal")
        code = payload.get("coupon")
        member = payload.get("member")
        lower = 0 if bug == "lower_limit" else 1
        upper = 99999 if bug == "upper_limit" else 100000
        if (set(payload) != {"subtotal", "coupon", "member"}
                or type(amount) is not int or not lower <= amount <= upper
                or type(member) is not bool or type(code) is not str
                or (code not in ("NONE", "SAVE10") and bug != "unknown_code")):
            return JSONResponse({"error": "invalid"}, status_code=422)
        loyalty = (4 if bug == "member_rate" else 5) if member else 0
        threshold = 2001 if bug == "coupon_at_min" else 2000
        promo = 10 if code == "SAVE10" and amount >= threshold else 0
        rate = loyalty + promo if bug == "stacking" else max(loyalty, promo)
        discount = (amount * rate + (50 if bug == "rounding" else 0)) // 100
        basis = amount - discount if bug == "shipping_basis" else amount
        shipping = 0 if basis >= (5001 if bug == "shipping_at_min" else 5000) else 300
        return dict(discount=discount, shipping=shipping, total=amount-discount+shipping)

    return app

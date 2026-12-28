# POST /quote

This fictional shop uses integer cents and exactly three fields. A request contains
integer subtotal, boolean member and string coupon. A valid subtotal is from 1
through 100000 inclusive. Coupon is either NONE or SAVE10. Any violation returns
HTTP 422 with {"error": "invalid"}. Missing or extra keys are invalid. Numeric
strings and boolean subtotals are invalid.

A member gets 5% off. SAVE10 gives 10% off when the subtotal is at least 2000.
Use the larger eligible discount. Round the discount down to whole cents.
Shipping costs 300 cents below an original subtotal of 5000. At 5000 or higher
shipping is free. Return HTTP 200 with {"discount": D, "shipping": S, "total": T}
where total is original subtotal minus discount plus shipping.

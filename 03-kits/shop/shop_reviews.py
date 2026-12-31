"""Verified buyer reviews block for the kit shop pages (moved out of build_shop.py on 23 Dec 2026, one job per file)."""


def _h(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def _origin(base):
    """https://host part of the base address (the privacy notice lives at the site root)."""
    scheme, _, rest = base.partition("://")
    return f"{scheme}://{rest.partition('/')[0]}"


RV_CSS = """
/* verified buyer reviews (22 Dec 2026): filled by reviews.js, hidden when none are shown */
.rv{margin:40px 0 0}.rv h2{margin-top:0}
.rv-sum{margin:0 0 12px;font-weight:600}
.rv-l{list-style:none;margin:0;padding:0}
.rv-i{border-top:1px solid var(--rule);padding:16px 0}
.rv-top{display:flex;flex-wrap:wrap;align-items:baseline;gap:4px 12px;margin:0}
.rv-s{color:var(--gold);letter-spacing:2px}
.rv-v{font-size:13px;font-weight:600;color:var(--ok)}
.rv-t{margin:8px 0 0;white-space:pre-line;max-width:65ch}
.rv-d{display:block;margin:4px 0 0;font-size:13px;color:var(--muted)}
.rv-sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
.rv-more{display:inline-flex;align-items:center;min-height:44px;margin:8px 0 0;padding:0 16px;border:1px solid var(--rule);border-radius:var(--r-m);background:var(--panel);color:var(--accent);font:600 var(--t-sm,14px) var(--f-body);cursor:pointer}
.rv .note a{display:inline-flex;align-items:center;min-height:44px}
"""


def reviews(product, base, label="Reviews from verified buyers"):
    """Verified buyer reviews (22 Dec 2026): an empty, hidden block that reviews.js fills from /reviews/api/<product> only when
    buyers have agreed to show reviews. No reviews shown = nothing on the page (no placeholder, no made-up text)."""
    hid = "rv-h-" + product.replace("/", "-")
    return (f'<section class="rv" id="reviews" data-reviews="{_h(product)}" aria-labelledby="{hid}" hidden><h2 id="{hid}">{_h(label)}</h2>'
            f'<p class="rv-sum"></p><ul class="rv-l"></ul><p class="note">Every review comes from a paid order, and every rating is shown, '
            f'low ones too. <a href="{_h(_origin(base))}/reviews-policy">How reviews work</a></p></section>')

"""The moving parts of the kit pages (shop_moving.py): what they promise, and that their pictures are there."""
import pathlib, sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import shop_moving as M  # noqa: E402


def test_buy_bar_never_promises_a_closed_payment_page():
    """On phones the bar repeats the price; its button opens the pay page only when there is one (24 Dec 2026)."""
    assert M.buybar('<a class="btn pay" href="/kits/pay/ssc-cgl/">Buy</a>', "₹199", "/kits/notes/ssc-cgl/").count('href="/kits/pay/ssc-cgl/">Buy now') == 1
    assert 'href="/kits/notes/ssc-cgl/">Read free notes' in M.buybar('<p class="soon">Payment page opens soon.</p>', "₹199", "/kits/notes/ssc-cgl/")
    assert M.buybar('<input class="agechk"><a class="btn pay" href="https://rzp.io/x">Buy</a>', "₹199", "") == ""  # the 18+ box comes first
    assert M.buybar('<p class="soon">x</p>', "₹199", "") == ""


def test_gallery_shows_real_screens_and_says_whose_they_are():
    html = M.gallery("ssc-cgl", "SSC CGL", "/kits")
    for name, _, alt in M.SCREENS:
        assert (HERE / "img" / f"tracker-{name}.webp").is_file() and f'alt="{alt}"' in html
    assert "for GATE 2027 CS, with sample progress" in html and "Yours has the SSC CGL topics" in html
    assert "<b>x" not in M.gallery("x", "<b>x", "/kits")

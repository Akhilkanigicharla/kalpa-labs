"""Moving parts of the kit pages, from the grove kit (00-hq/design/GROVE-10.md): the screen gallery and the phone buy bar."""
import html, re

GROVE = '<link rel="stylesheet" href="/grove.css"><script src="/grove.js" defer></script>'   # moving parts, 00-hq/design/GROVE-10.md
SCREENS = (("today", "<b>Today:</b> what to study and what to revise", "Today screen: 64 days to the exam, a 25-minute study timer and seven topics for the day"),
           ("progress", "<b>Progress:</b> how far you are in every subject", "Progress screen: 20% of the syllabus started, with a level for each topic"),
           ("mocks", "<b>Mock tests:</b> your scores as one line", "Mock tests screen: four test scores drawn as a rising line"))


def gallery(kit, short, pre):
    """Swipe through three real tracker screens (GROVE-10.md part 6; pictures from 03-kits/tracker-app/shots.py)."""
    whose = "with sample progress" if kit == "gate-2027-cs" else f"for GATE 2027 CS, with sample progress. Yours has the {html.escape(short)} topics"
    items = "".join(f'<li><figure><img src="{pre}/img/tracker-{f}.webp" width="390" height="844" loading="lazy" alt="{alt}">'
                    f"<figcaption>{cap}</figcaption></figure></li>" for f, cap, alt in SCREENS)
    return (f'<h2 id="look-h">Look inside the tracker</h2><div class="kl-g-gallery" data-kl-word="screen"><ul class="kl-g-track" tabindex="0" aria-labelledby="look-h">{items}</ul></div>'
            f'<p class="note">Real screens of the tracker {whose}.</p>')


def buybar(buy, price, nlink_href):
    """On phones, the price and one button once the price card has scrolled away (GROVE-10.md part 8). While payments are
    closed the button opens the free notes instead, so it never promises a payment page that is not there."""
    m = re.search(r'<a class="btn pay" href="([^"]+)"', buy)
    if m and 'class="agechk"' not in buy:
        href, label = m.group(1), "Buy now"
    elif nlink_href:
        href, label = nlink_href, "Read free notes"
    else:
        return ""
    return (f'<div class="kl-g-buybar" data-kl-buybar="#buy" role="region" aria-label="Price"><p><b>{price}</b><small>One payment, no expiry</small></p>'
            f'<a href="{href}">{label}</a></div>')

// Where the buyer is (GROVE-10.md part 9): kit chosen, now the email and payment, then the kit. paid() moves it on.
const LEAF = '<svg viewBox="0 0 32 32" aria-hidden="true" focusable="false"><path pathLength="1" d="M10 16.5l4.5 4.5L23 12"/></svg>';
export const STEPS = `<ol class="kl-g-steps" id="steps" aria-label="Checkout steps"><li class="is-done">${LEAF}<span class="kl-g-sr">Done: </span>Kit chosen</li><li aria-current="step">${LEAF}<span class="kl-g-sr"></span>Email and payment</li><li>${LEAF}<span class="kl-g-sr"></span>Get your kit</li></ol>`;

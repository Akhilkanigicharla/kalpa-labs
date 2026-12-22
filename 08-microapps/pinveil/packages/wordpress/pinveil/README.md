# PinVeil for WordPress

A free plugin (GPL-2.0-or-later, as WordPress requires) that puts a PinVeil PIN pad on a page. It is only
glue: it calls the PinVeil API from your server and loads PinVeil's public browser script
(`pinveil.min.js`) from the address in Settings > PinVeil. That script and the PinVeil service are not part
of this plugin and are not GPL.

## Quickstart (5 lines)
1. Copy the `pinveil` folder to `wp-content/plugins/` and activate **PinVeil**.
2. Settings > PinVeil: paste your `pv_secret_test_…` key (stored in wp_options, shown afterwards only as `pv_secret_test_…abcd`).
3. Set each person's PIN from your own code: `PinVeil_API::request( 'POST', '/accounts', array( 'user' => 'wp_' . $id, 'pin' => $pin ) )`.
4. Add `[pinveil mode="shuffle"]` (or the **PinVeil PIN pad** block) to a page for logged-in people.
5. React to a match: `add_action( 'pinveil_verified', function ( $wp_user_id ) { /* unlock */ } );` or `pinveil_recently_verified( $id )`.

## How it stays safe
- The page gets an empty box. The browser asks `POST /wp-json/pinveil/v1/session` (wp_rest nonce, logged-in
  `read` capability, 20 sessions per 10 minutes per person or IP) for a one-entry token; pages can be cached.
- Shortcode `user` and `mode` are signed with an HMAC of your site's salts, so a visitor can't ask for another
  person's pad. `user="current"` (default) means the logged-in person (`wp_<id>`, filter `pinveil_user_id`).
  A fixed user (for a kiosk) only works in posts written by an administrator.
- When the pad finishes, the browser asks `POST /wp-json/pinveil/v1/result`; your server calls PinVeil's
  `/verify` with the secret key, checks the answer is for the same person and visitor, and only then fires
  `pinveil_verified` / `pinveil_result`. The browser learns only ok / not ok.
- All output is escaped; options are sanitised (https only, `pv_secret_` keys only); `uninstall.php` removes them.

## Shortcode
`[pinveil user="current" mode="shuffle|shift|veil" redirect="/my-account/"]` (redirect must be on your site).

## Not done here
No PIN set-up screen for customers yet (use your own form and `PinVeil_API::request`). The public script
address must be live before pages work. Not submitted to wordpress.org.

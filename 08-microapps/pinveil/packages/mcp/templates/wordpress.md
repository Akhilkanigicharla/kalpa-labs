1. Copy the `pinveil` plugin folder into `wp-content/plugins/` and activate it.
2. Settings > PinVeil: paste your `pv_secret_test_` key (stored on the server, shown masked).
3. Put `[pinveil mode="shuffle"]` (or the PinVeil PIN pad block) on a page for logged-in people.
4. In your theme or plugin: `add_action( 'pinveil_verified', function ( $wp_user_id ) { /* unlock */ } );`

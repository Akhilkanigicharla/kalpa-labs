<?php
/**
 * Settings > PinVeil: secret key (stored in wp_options, never shown again in full), API base, script URL.
 *
 * @package PinVeil
 */

defined( 'ABSPATH' ) || exit;

add_action( 'admin_menu', 'pinveil_admin_menu' );
add_action( 'admin_init', 'pinveil_register_settings' );

/**
 * Add the settings page.
 */
function pinveil_admin_menu() {
	add_options_page( __( 'PinVeil', 'pinveil' ), __( 'PinVeil', 'pinveil' ), 'manage_options', 'pinveil', 'pinveil_settings_page' );
}

/**
 * Register the three options with sanitizers.
 */
function pinveil_register_settings() {
	register_setting( 'pinveil', 'pinveil_secret_key', array( 'type' => 'string', 'sanitize_callback' => 'pinveil_sanitize_key', 'show_in_rest' => false, 'default' => '' ) );
	register_setting( 'pinveil', 'pinveil_api_base', array( 'type' => 'string', 'sanitize_callback' => 'pinveil_sanitize_https', 'show_in_rest' => false, 'default' => PINVEIL_DEFAULT_API ) );
	register_setting( 'pinveil', 'pinveil_script_url', array( 'type' => 'string', 'sanitize_callback' => 'pinveil_sanitize_https', 'show_in_rest' => false, 'default' => PINVEIL_DEFAULT_SCRIPT ) );
}

/**
 * Keep the saved key when the field is left empty; accept only pv_secret_test_/pv_secret_live_ keys.
 *
 * @param mixed $value Submitted value.
 * @return string
 */
function pinveil_sanitize_key( $value ) {
	$old   = (string) get_option( 'pinveil_secret_key', '' );
	$value = trim( (string) $value );
	if ( '' === $value ) {
		return $old;
	}
	if ( ! preg_match( '/^pv_secret_(test|live)_[A-Za-z0-9_-]{8,200}$/', $value ) ) {
		add_settings_error( 'pinveil_secret_key', 'pinveil_bad_key', __( 'That is not a PinVeil secret key (it starts with pv_secret_test_ or pv_secret_live_). The old key was kept.', 'pinveil' ) );
		return $old;
	}
	return $value;
}

/**
 * Accept only https URLs.
 *
 * @param mixed $value Submitted value.
 * @return string
 */
function pinveil_sanitize_https( $value ) {
	$url = esc_url_raw( trim( (string) $value ), array( 'https' ) );
	return $url ? untrailingslashit( $url ) : '';
}

/**
 * Show a saved key as pv_secret_live_…wxyz.
 *
 * @param string $key Secret key.
 * @return string
 */
function pinveil_mask_key( $key ) {
	if ( ! preg_match( '/^(pv_secret_(?:test|live)_)/', $key, $m ) ) {
		return '';
	}
	return $m[1] . '…' . substr( $key, -4 );
}

/**
 * Render the settings page.
 */
function pinveil_settings_page() {
	if ( ! current_user_can( 'manage_options' ) ) {
		return;
	}
	$key = (string) get_option( 'pinveil_secret_key', '' );
	?>
	<div class="wrap">
		<h1><?php esc_html_e( 'PinVeil', 'pinveil' ); ?></h1>
		<p><?php esc_html_e( 'Your secret key stays on this server. Visitors only ever get a one-entry session token.', 'pinveil' ); ?></p>
		<form method="post" action="options.php" autocomplete="off">
			<?php settings_fields( 'pinveil' ); ?>
			<table class="form-table" role="presentation">
				<tr>
					<th scope="row"><label for="pinveil_secret_key"><?php esc_html_e( 'Secret key', 'pinveil' ); ?></label></th>
					<td>
						<input type="password" id="pinveil_secret_key" name="pinveil_secret_key" value="" class="regular-text" autocomplete="new-password" spellcheck="false" />
						<p class="description">
							<?php
							if ( $key ) {
								/* translators: %s: masked key such as pv_secret_live_…wxyz */
								echo esc_html( sprintf( __( 'Saved: %s. Leave empty to keep it.', 'pinveil' ), pinveil_mask_key( $key ) ) );
							} else {
								esc_html_e( 'Paste the pv_secret_test_ or pv_secret_live_ key from your PinVeil dashboard.', 'pinveil' );
							}
							?>
						</p>
					</td>
				</tr>
				<tr>
					<th scope="row"><label for="pinveil_api_base"><?php esc_html_e( 'API address', 'pinveil' ); ?></label></th>
					<td><input type="url" id="pinveil_api_base" name="pinveil_api_base" value="<?php echo esc_attr( (string) get_option( 'pinveil_api_base', PINVEIL_DEFAULT_API ) ); ?>" class="regular-text code" /></td>
				</tr>
				<tr>
					<th scope="row"><label for="pinveil_script_url"><?php esc_html_e( 'Pad script address', 'pinveil' ); ?></label></th>
					<td><input type="url" id="pinveil_script_url" name="pinveil_script_url" value="<?php echo esc_attr( (string) get_option( 'pinveil_script_url', PINVEIL_DEFAULT_SCRIPT ) ); ?>" class="regular-text code" />
					<p class="description"><?php esc_html_e( 'Where pinveil.min.js is loaded from (https only).', 'pinveil' ); ?></p></td>
				</tr>
			</table>
			<?php submit_button(); ?>
		</form>
		<h2><?php esc_html_e( 'Use it', 'pinveil' ); ?></h2>
		<p><code>[pinveil mode="shuffle"]</code> <?php esc_html_e( 'or add the PinVeil block. The person must be logged in; the PIN is checked for their own account.', 'pinveil' ); ?></p>
		<p><?php esc_html_e( 'When a PIN matches, the action pinveil_verified runs with the WordPress user id, so your theme or plugin can unlock what you need.', 'pinveil' ); ?></p>
	</div>
	<?php
}

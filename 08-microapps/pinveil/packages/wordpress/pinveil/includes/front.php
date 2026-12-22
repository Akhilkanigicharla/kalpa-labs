<?php
/**
 * [pinveil] shortcode and the PinVeil block. Both print an empty container; the browser asks this site's
 * REST route for a session (so cached pages never share a token) and then loads PinVeil's public script.
 *
 * @package PinVeil
 */

defined( 'ABSPATH' ) || exit;

add_action( 'init', 'pinveil_register_front' );

/**
 * Register the shortcode, scripts and block.
 */
function pinveil_register_front() {
	add_shortcode( 'pinveil', 'pinveil_shortcode' );
	$script = (string) get_option( 'pinveil_script_url', PINVEIL_DEFAULT_SCRIPT );
	if ( 0 === strpos( $script, 'https://' ) ) {
		wp_register_script( 'pinveil-sdk', $script, array(), null, array( 'in_footer' => true, 'strategy' => 'defer' ) ); // phpcs:ignore WordPress.WP.EnqueuedResourceParameters.MissingVersion -- versioned by its own URL
	}
	wp_register_script( 'pinveil-wp', plugins_url( 'assets/pinveil-wp.js', PINVEIL_WP_FILE ), array( 'pinveil-sdk' ), PINVEIL_WP_VERSION, array( 'in_footer' => true, 'strategy' => 'defer' ) );
	wp_register_script( 'pinveil-block-editor', plugins_url( 'blocks/pad/editor.js', PINVEIL_WP_FILE ), array( 'wp-blocks', 'wp-element', 'wp-block-editor', 'wp-components', 'wp-i18n', 'wp-server-side-render' ), PINVEIL_WP_VERSION, true );
	register_block_type( dirname( PINVEIL_WP_FILE ) . '/blocks/pad', array( 'render_callback' => 'pinveil_render_block' ) );
}

/**
 * Sign the shortcode's user + mode so a visitor can't ask for another person's pad.
 *
 * @param string $user User attribute (current or a PinVeil user id).
 * @param string $mode Mode.
 * @return string
 */
function pinveil_sign( $user, $mode ) {
	return hash_hmac( 'sha256', $user . '|' . $mode, wp_salt( 'auth' ) . 'pinveil' );
}

/**
 * Normalise shortcode/block attributes.
 *
 * @param array $atts Raw attributes.
 * @return array|null user, mode, redirect; null if invalid.
 */
function pinveil_clean_atts( $atts ) {
	$a    = shortcode_atts( array( 'user' => 'current', 'mode' => 'shuffle', 'redirect' => '' ), $atts, 'pinveil' );
	$user = sanitize_text_field( (string) $a['user'] );
	$mode = in_array( $a['mode'], array( 'shuffle', 'shift', 'veil' ), true ) ? $a['mode'] : 'shuffle';
	if ( 'current' !== $user && ! preg_match( '/^[A-Za-z0-9._@-]{1,64}$/', $user ) ) {
		return null;
	}
	$redirect = $a['redirect'] ? wp_validate_redirect( esc_url_raw( (string) $a['redirect'] ), '' ) : '';
	return array( 'user' => $user, 'mode' => $mode, 'redirect' => $redirect );
}

/**
 * Shortcode: [pinveil user="current" mode="shuffle|shift|veil" redirect="/account/"].
 *
 * @param array $atts Attributes.
 * @return string HTML.
 */
function pinveil_shortcode( $atts ) {
	$a = pinveil_clean_atts( (array) $atts );
	if ( ! $a ) {
		return current_user_can( 'edit_posts' ) ? '<p>' . esc_html__( 'PinVeil: the user attribute may only use A-Z a-z 0-9 . _ @ -', 'pinveil' ) . '</p>' : '';
	}
	// a fixed PinVeil user (a kiosk or staff pad) only counts when an administrator wrote the post
	if ( 'current' !== $a['user'] ) {
		$post = get_post();
		if ( ! $post || ! user_can( (int) $post->post_author, 'manage_options' ) ) {
			return current_user_can( 'edit_posts' ) ? '<p>' . esc_html__( 'PinVeil: only an administrator can set a fixed user. Use user="current".', 'pinveil' ) . '</p>' : '';
		}
	}
	if ( ! PinVeil_API::has_key() ) {
		return current_user_can( 'manage_options' ) ? '<p>' . esc_html__( 'PinVeil: add your secret key in Settings > PinVeil.', 'pinveil' ) . '</p>' : '';
	}
	if ( 'current' === $a['user'] && ! is_user_logged_in() ) {
		return '<p class="pinveil-login">' . esc_html__( 'Please log in to enter your PIN.', 'pinveil' ) . '</p>';
	}
	wp_enqueue_script( 'pinveil-wp' );
	wp_localize_script(
		'pinveil-wp',
		'PinVeilWP',
		array(
			'rest'    => esc_url_raw( rest_url( 'pinveil/v1/' ) ),
			'nonce'   => wp_create_nonce( 'wp_rest' ),
			'apiBase' => PinVeil_API::base(),
			'text'    => array(
				'checking' => __( 'Checking…', 'pinveil' ),
				'ok'       => __( 'PIN accepted.', 'pinveil' ),
				'no'       => __( 'That PIN was not accepted.', 'pinveil' ),
				'locked'   => __( 'Too many tries. Please wait and try again.', 'pinveil' ),
				'error'    => __( 'Something went wrong. Please reload the page.', 'pinveil' ),
			),
		)
	);
	return sprintf(
		'<div class="pinveil-wp" data-user="%1$s" data-mode="%2$s" data-sig="%3$s" data-redirect="%4$s"></div><p class="pinveil-wp-status" role="status" aria-live="polite"></p>',
		esc_attr( $a['user'] ),
		esc_attr( $a['mode'] ),
		esc_attr( pinveil_sign( $a['user'], $a['mode'] ) ),
		esc_url( $a['redirect'] )
	);
}

/**
 * Block render: same as the shortcode.
 *
 * @param array $attributes Block attributes.
 * @return string HTML.
 */
function pinveil_render_block( $attributes ) {
	return pinveil_shortcode(
		array(
			'user'     => isset( $attributes['user'] ) ? (string) $attributes['user'] : 'current',
			'mode'     => isset( $attributes['mode'] ) ? (string) $attributes['mode'] : 'shuffle',
			'redirect' => isset( $attributes['redirect'] ) ? (string) $attributes['redirect'] : '',
		)
	);
}

/**
 * The PinVeil user id for a pad: "current" means this WordPress user (filterable).
 *
 * @param string $user User attribute.
 * @return string Empty string if nobody is logged in for "current".
 */
function pinveil_resolve_user( $user ) {
	if ( 'current' !== $user ) {
		return $user;
	}
	$id = get_current_user_id();
	return $id ? (string) apply_filters( 'pinveil_user_id', 'wp_' . $id, $id ) : '';
}

/**
 * Whether this WordPress user matched their PIN in the last $seconds (default 5 minutes).
 *
 * @param int $user_id WordPress user id.
 * @param int $seconds Window.
 * @return bool
 */
function pinveil_recently_verified( $user_id, $seconds = 300 ) {
	$t = (int) get_user_meta( (int) $user_id, 'pinveil_verified_at', true );
	return $t > 0 && ( time() - $t ) <= (int) $seconds;
}

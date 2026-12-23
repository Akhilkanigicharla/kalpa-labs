<?php
/**
 * REST routes the pad's page calls (cookie auth + wp_rest nonce). The secret key is used only here.
 *   POST /wp-json/pinveil/v1/session  {user, mode, sig}  -> {session, token, pairUrl?}
 *   POST /wp-json/pinveil/v1/result   {session}          -> {ok, result, redirect?}
 *
 * @package PinVeil
 */

defined( 'ABSPATH' ) || exit;

add_action( 'rest_api_init', 'pinveil_rest_routes' );

/**
 * Register routes.
 */
function pinveil_rest_routes() {
	$common = array(
		'methods'             => 'POST',
		'permission_callback' => 'pinveil_rest_permission',
	);
	register_rest_route(
		'pinveil/v1',
		'/session',
		$common + array(
			'callback' => 'pinveil_rest_session',
			'args'     => array(
				'user' => array( 'type' => 'string', 'required' => true, 'pattern' => '^(current|[A-Za-z0-9._@-]{1,64})$' ),
				'mode' => array( 'type' => 'string', 'required' => true, 'enum' => array( 'shuffle', 'shift', 'veil' ) ),
				'sig'  => array( 'type' => 'string', 'required' => true, 'pattern' => '^[a-f0-9]{64}$' ),
			),
		)
	);
	register_rest_route(
		'pinveil/v1',
		'/result',
		$common + array(
			'callback' => 'pinveil_rest_result',
			'args'     => array(
				'session' => array( 'type' => 'string', 'required' => true, 'pattern' => '^ses_[A-Za-z0-9_-]{8,64}$' ),
			),
		)
	);
}

/**
 * Nonce check for every caller (logged in or not), plus `read` for logged-in users.
 *
 * @param WP_REST_Request $req Request.
 * @return true|WP_Error
 */
function pinveil_rest_permission( $req ) {
	if ( ! wp_verify_nonce( (string) $req->get_header( 'x_wp_nonce' ), 'wp_rest' ) ) {
		return new WP_Error( 'pinveil_bad_nonce', __( 'Please reload the page.', 'pinveil' ), array( 'status' => 403 ) );
	}
	if ( is_user_logged_in() && ! current_user_can( 'read' ) ) {
		return new WP_Error( 'pinveil_forbidden', __( 'Not allowed.', 'pinveil' ), array( 'status' => 403 ) );
	}
	return true;
}

/**
 * Limit how many sessions one visitor (WordPress user or IP) can start: 20 per 10 minutes.
 *
 * @return bool True if allowed.
 */
function pinveil_rate_ok() {
	$who = get_current_user_id() ? 'u' . get_current_user_id() : 'ip' . md5( isset( $_SERVER['REMOTE_ADDR'] ) ? sanitize_text_field( wp_unslash( $_SERVER['REMOTE_ADDR'] ) ) : '' );
	$key = 'pinveil_rl_' . $who;
	$n   = (int) get_transient( $key );
	if ( $n >= 20 ) {
		return false;
	}
	set_transient( $key, $n + 1, 10 * MINUTE_IN_SECONDS );
	return true;
}

/**
 * Create a session for the signed user + mode.
 *
 * @param WP_REST_Request $req Request.
 * @return WP_REST_Response|WP_Error
 */
function pinveil_rest_session( $req ) {
	$user = (string) $req['user'];
	$mode = (string) $req['mode'];
	if ( ! hash_equals( pinveil_sign( $user, $mode ), (string) $req['sig'] ) ) {
		return new WP_Error( 'pinveil_bad_sig', __( 'Please reload the page.', 'pinveil' ), array( 'status' => 403 ) );
	}
	$pv_user = pinveil_resolve_user( $user );
	if ( '' === $pv_user ) {
		return new WP_Error( 'pinveil_login', __( 'Please log in to enter your PIN.', 'pinveil' ), array( 'status' => 401 ) );
	}
	if ( ! pinveil_rate_ok() ) {
		return new WP_Error( 'pinveil_rate', __( 'Too many tries. Please wait a few minutes.', 'pinveil' ), array( 'status' => 429 ) );
	}
	$r = PinVeil_API::create_session( $pv_user, $mode );
	if ( is_wp_error( $r ) ) {
		return $r;
	}
	if ( empty( $r['session'] ) || empty( $r['token'] ) || ! preg_match( '/^ses_[A-Za-z0-9_-]{8,64}$/', (string) $r['session'] ) ) {
		return new WP_Error( 'pinveil_bad_response', __( 'PinVeil could not do that right now.', 'pinveil' ), array( 'status' => 502 ) );
	}
	// remember who this session is for; only this visitor may read its result
	set_transient(
		'pinveil_s_' . md5( $r['session'] ),
		array( 'pv_user' => $pv_user, 'wp_user' => get_current_user_id(), 'user' => $user ),
		10 * MINUTE_IN_SECONDS
	);
	$out = array( 'session' => (string) $r['session'], 'token' => (string) $r['token'] );
	if ( ! empty( $r['pair_url'] ) && 0 === strpos( (string) $r['pair_url'], 'https://' ) ) {
		$out['pairUrl'] = esc_url_raw( (string) $r['pair_url'] );
	}
	return rest_ensure_response( $out );
}

/**
 * Ask PinVeil for the result (server to server) and act on it here; the browser only learns ok/not ok.
 *
 * @param WP_REST_Request $req Request.
 * @return WP_REST_Response|WP_Error
 */
function pinveil_rest_result( $req ) {
	$session = (string) $req['session'];
	$key     = 'pinveil_s_' . md5( $session );
	$meta    = get_transient( $key );
	if ( ! is_array( $meta ) || (int) $meta['wp_user'] !== get_current_user_id() ) {
		return new WP_Error( 'pinveil_unknown_session', __( 'Please start again.', 'pinveil' ), array( 'status' => 404 ) );
	}
	delete_transient( $key );
	$r = PinVeil_API::verify( $session );
	if ( is_wp_error( $r ) ) {
		return $r;
	}
	// the answer must be about the person this site asked for
	if ( ! isset( $r['user'], $r['result'] ) || ! hash_equals( (string) $meta['pv_user'], (string) $r['user'] ) ) {
		return new WP_Error( 'pinveil_mismatch', __( 'Please start again.', 'pinveil' ), array( 'status' => 409 ) );
	}
	$result = in_array( $r['result'], array( 'match', 'no_match', 'locked' ), true ) ? $r['result'] : 'no_match';
	$wp_id  = (int) $meta['wp_user'];
	if ( 'match' === $result && $wp_id && 'current' === $meta['user'] ) {
		update_user_meta( $wp_id, 'pinveil_verified_at', time() );
	}
	/**
	 * Fires after PinVeil answered for a finished pad.
	 *
	 * @param string $result  match|no_match|locked.
	 * @param int    $wp_id   WordPress user id (0 if logged out).
	 * @param string $pv_user PinVeil user id.
	 * @param array  $r       Full /verify answer (no PIN in it).
	 */
	do_action( 'pinveil_result', $result, $wp_id, (string) $meta['pv_user'], $r );
	if ( 'match' === $result ) {
		do_action( 'pinveil_verified', $wp_id, (string) $meta['pv_user'], $r );
	}
	return rest_ensure_response(
		array(
			'ok'            => 'match' === $result,
			'result'        => $result,
			'retry_after_s' => isset( $r['retry_after_s'] ) ? (int) $r['retry_after_s'] : 0,
		)
	);
}

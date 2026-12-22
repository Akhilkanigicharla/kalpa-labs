<?php
/**
 * Server-side calls to the PinVeil API (spec/API.md, business routes) with the secret key from wp_options.
 *
 * @package PinVeil
 */

defined( 'ABSPATH' ) || exit;

/**
 * Small client over wp_remote_request. The secret key never leaves this class.
 */
class PinVeil_API {

	/**
	 * Whether a secret key is saved.
	 *
	 * @return bool
	 */
	public static function has_key() {
		return (bool) preg_match( '/^pv_secret_(test|live)_[A-Za-z0-9_-]{8,}$/', (string) get_option( 'pinveil_secret_key', '' ) );
	}

	/**
	 * API base URL from settings, https only.
	 *
	 * @return string
	 */
	public static function base() {
		$base = untrailingslashit( (string) get_option( 'pinveil_api_base', PINVEIL_DEFAULT_API ) );
		return 0 === strpos( $base, 'https://' ) ? $base : PINVEIL_DEFAULT_API;
	}

	/**
	 * Call one route.
	 *
	 * @param string     $method HTTP method.
	 * @param string     $path   Route path, e.g. /sessions.
	 * @param array|null $body   JSON body.
	 * @return array|WP_Error Decoded JSON, or WP_Error with the API's error code.
	 */
	public static function request( $method, $path, $body = null ) {
		if ( ! self::has_key() ) {
			return new WP_Error( 'pinveil_no_key', __( 'PinVeil is not set up yet.', 'pinveil' ), array( 'status' => 503 ) );
		}
		$args = array(
			'method'      => $method,
			'timeout'     => 10,
			'redirection' => 0,
			'headers'     => array(
				'Authorization' => 'Bearer ' . get_option( 'pinveil_secret_key' ),
				'Accept'        => 'application/json',
				'User-Agent'    => 'pinveil-wordpress/' . PINVEIL_WP_VERSION,
			),
		);
		if ( null !== $body ) {
			$args['headers']['Content-Type'] = 'application/json';
			$args['body']                    = wp_json_encode( $body );
		}
		$res = wp_remote_request( self::base() . $path, $args );
		if ( is_wp_error( $res ) ) {
			return new WP_Error( 'pinveil_network', __( 'Could not reach PinVeil. Please try again.', 'pinveil' ), array( 'status' => 502 ) );
		}
		$status = (int) wp_remote_retrieve_response_code( $res );
		$data   = json_decode( (string) wp_remote_retrieve_body( $res ), true );
		if ( $status >= 200 && $status < 300 ) {
			return is_array( $data ) ? $data : array();
		}
		$code = ( is_array( $data ) && isset( $data['error']['code'] ) ) ? sanitize_key( $data['error']['code'] ) : 'http_' . $status;
		return new WP_Error( 'pinveil_' . $code, __( 'PinVeil could not do that right now.', 'pinveil' ), array( 'status' => $status ) );
	}

	/**
	 * Start one PIN entry.
	 *
	 * @param string $user PinVeil user id.
	 * @param string $mode shuffle|shift|veil.
	 * @return array|WP_Error
	 */
	public static function create_session( $user, $mode ) {
		return self::request( 'POST', '/sessions', array( 'user' => $user, 'mode' => $mode ) );
	}

	/**
	 * Read a finished session's result once.
	 *
	 * @param string $session ses_… id.
	 * @return array|WP_Error
	 */
	public static function verify( $session ) {
		return self::request( 'POST', '/verify', array( 'session' => $session ) );
	}
}

<?php
/**
 * Remove PinVeil's options when the plugin is deleted.
 *
 * @package PinVeil
 */

defined( 'WP_UNINSTALL_PLUGIN' ) || exit;

delete_option( 'pinveil_secret_key' );
delete_option( 'pinveil_api_base' );
delete_option( 'pinveil_script_url' );
delete_metadata( 'user', 0, 'pinveil_verified_at', '', true );

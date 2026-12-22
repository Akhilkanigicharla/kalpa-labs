<?php
/**
 * Plugin Name:       PinVeil
 * Description:       Adds a PinVeil PIN pad to pages with the [pinveil] shortcode or the PinVeil block. The pad's digits never enter the page; your site checks the result on the server.
 * Version:           0.2.0
 * Requires at least: 6.3
 * Requires PHP:      7.4
 * Author:            Kalpa Labs
 * License:           GPL-2.0-or-later
 * License URI:       https://www.gnu.org/licenses/gpl-2.0.html
 * Text Domain:       pinveil
 *
 * This plugin is free software under the GPL. It is only glue: it talks to the PinVeil API from your server
 * and loads PinVeil's public browser script from the URL in Settings > PinVeil. That script is not part of
 * this plugin.
 */

defined( 'ABSPATH' ) || exit;

define( 'PINVEIL_WP_VERSION', '0.2.0' );
define( 'PINVEIL_WP_FILE', __FILE__ );
define( 'PINVEIL_DEFAULT_API', 'https://kalpalabs.dpdns.org/pinveil/api/v1' );
define( 'PINVEIL_DEFAULT_SCRIPT', 'https://kalpalabs.dpdns.org/pinveil/sdk/pinveil.min.js' );

require_once __DIR__ . '/includes/class-pinveil-api.php';
require_once __DIR__ . '/includes/settings.php';
require_once __DIR__ . '/includes/front.php';
require_once __DIR__ . '/includes/rest.php';

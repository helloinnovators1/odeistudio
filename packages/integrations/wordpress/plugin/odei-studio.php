<?php
/**
 * Plugin Name: ODEI Studio
 * Plugin URI: https://github.com/helloinnovators1/odeistudio
 * Description: A governed, privacy-conscious connector between WordPress and the ODEI Studio ecosystem.
 * Version: 0.1.0
 * Requires at least: 6.5
 * Requires PHP: 7.4
 * Author: ODEI Studio
 * License: GPL-2.0-or-later
 * License URI: https://www.gnu.org/licenses/gpl-2.0.html
 * Text Domain: odei-studio
 *
 * @package ODEIStudio
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

define( 'ODEI_STUDIO_VERSION', '0.1.0' );
define( 'ODEI_STUDIO_FILE', __FILE__ );
define( 'ODEI_STUDIO_PATH', plugin_dir_path( __FILE__ ) );

require_once ODEI_STUDIO_PATH . 'includes/class-odei-site-intelligence.php';
require_once ODEI_STUDIO_PATH . 'includes/class-odei-admin.php';

add_action(
	'plugins_loaded',
	static function (): void {
		ODEI_Site_Intelligence::init();
		ODEI_Admin::init();
	}
);

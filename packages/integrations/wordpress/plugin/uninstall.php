<?php
/**
 * ODEI plugin uninstall handler.
 *
 * @package ODEIStudio
 */

if ( ! defined( 'WP_UNINSTALL_PLUGIN' ) ) {
	exit;
}

// Version 0.1.0 stores no options, credentials, custom tables or user data.
// Future versions must delete only ODEI-owned data and must not touch site content.

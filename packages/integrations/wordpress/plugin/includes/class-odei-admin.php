<?php
/**
 * ODEI connector administration screen.
 *
 * @package ODEIStudio
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

/**
 * Provides local status without initiating external network requests.
 */
final class ODEI_Admin {

	/**
	 * Register admin hooks.
	 *
	 * @return void
	 */
	public static function init(): void {
		add_action( 'admin_menu', array( __CLASS__, 'register_menu' ) );
	}

	/**
	 * Register the ODEI top-level settings page.
	 *
	 * @return void
	 */
	public static function register_menu(): void {
		add_menu_page(
			__( 'ODEI Studio', 'odei-studio' ),
			__( 'ODEI Studio', 'odei-studio' ),
			'manage_options',
			'odei-studio',
			array( __CLASS__, 'render_page' ),
			'dashicons-admin-generic',
			58
		);
	}

	/**
	 * Render a read-only status page.
	 *
	 * @return void
	 */
	public static function render_page(): void {
		if ( ! current_user_can( 'manage_options' ) ) {
			wp_die( esc_html__( 'You do not have permission to access ODEI Studio settings.', 'odei-studio' ) );
		}

		$summary = ODEI_Site_Intelligence::get_site_summary();
		$commerce = $summary['woocommerce'];
		?>
		<div class="wrap">
			<h1><?php echo esc_html__( 'ODEI Studio', 'odei-studio' ); ?></h1>
			<p><?php echo esc_html__( 'The local connector foundation is active. No external connection has been configured and no site data is being transmitted to ODEI.', 'odei-studio' ); ?></p>
			<h2><?php echo esc_html__( 'Site diagnostics', 'odei-studio' ); ?></h2>
			<table class="widefat striped" style="max-width: 680px">
				<tbody>
					<tr><th scope="row"><?php echo esc_html__( 'Site name', 'odei-studio' ); ?></th><td><?php echo esc_html( $summary['site_name'] ); ?></td></tr>
					<tr><th scope="row"><?php echo esc_html__( 'WordPress version', 'odei-studio' ); ?></th><td><?php echo esc_html( $summary['wordpress_version'] ); ?></td></tr>
					<tr><th scope="row"><?php echo esc_html__( 'PHP version', 'odei-studio' ); ?></th><td><?php echo esc_html( $summary['php_version'] ); ?></td></tr>
					<tr><th scope="row"><?php echo esc_html__( 'Multisite', 'odei-studio' ); ?></th><td><?php echo esc_html( $summary['is_multisite'] ? __( 'Yes', 'odei-studio' ) : __( 'No', 'odei-studio' ) ); ?></td></tr>
					<tr><th scope="row"><?php echo esc_html__( 'Active plugins', 'odei-studio' ); ?></th><td><?php echo esc_html( (string) $summary['active_plugin_count'] ); ?></td></tr>
					<tr><th scope="row"><?php echo esc_html__( 'WooCommerce', 'odei-studio' ); ?></th><td><?php echo esc_html( $commerce['active'] ? __( 'Active', 'odei-studio' ) : __( 'Not active', 'odei-studio' ) ); ?></td></tr>
					<tr><th scope="row"><?php echo esc_html__( 'WooCommerce version', 'odei-studio' ); ?></th><td><?php echo esc_html( $commerce['version'] ? $commerce['version'] : __( 'Not available', 'odei-studio' ) ); ?></td></tr>
					<tr><th scope="row"><?php echo esc_html__( 'HPOS configured', 'odei-studio' ); ?></th><td><?php echo esc_html( $commerce['hpos_configured'] ? __( 'Yes', 'odei-studio' ) : __( 'No', 'odei-studio' ) ); ?></td></tr>
				</tbody>
			</table>
			<p><code><?php echo esc_html( rest_url( 'odei/v1/site-summary' ) ); ?></code></p>
			<p><?php echo esc_html__( 'This endpoint requires an authenticated WordPress user with the manage_options capability. Commerce detection is local metadata only; no products, orders, customers or payment data are accessed. External pairing, remote jobs, write operations and MCP exposure are not enabled in this release.', 'odei-studio' ); ?></p>
		</div>
		<?php
	}
}

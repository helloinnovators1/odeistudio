<?php
/**
 * Read-only site intelligence for ODEI.
 *
 * @package ODEIStudio
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

/**
 * Exposes a deliberately small, administrator-authorized site summary.
 */
final class ODEI_Site_Intelligence {

	/**
	 * Register integration hooks.
	 *
	 * @return void
	 */
	public static function init(): void {
		add_action( 'rest_api_init', array( __CLASS__, 'register_rest_routes' ) );
		add_action( 'wp_abilities_api_categories_init', array( __CLASS__, 'register_ability_category' ) );
		add_action( 'wp_abilities_api_init', array( __CLASS__, 'register_abilities' ) );
	}

	/**
	 * Register the ODEI ability category when the WordPress Abilities API exists.
	 *
	 * @return void
	 */
	public static function register_ability_category(): void {
		if ( ! function_exists( 'wp_register_ability_category' ) ) {
			return;
		}

		wp_register_ability_category(
			'odei-site-intelligence',
			array(
				'label'       => __( 'ODEI Site Intelligence', 'odei-studio' ),
				'description' => __( 'Read-only diagnostics for an authorized ODEI site administrator.', 'odei-studio' ),
			)
		);
	}

	/**
	 * Register the read-only site summary ability.
	 *
	 * It is intentionally not marked public for MCP exposure. A site owner must
	 * explicitly configure an integration before external discovery is enabled.
	 *
	 * @return void
	 */
	public static function register_abilities(): void {
		if ( ! function_exists( 'wp_register_ability' ) ) {
			return;
		}

		wp_register_ability(
			'odei/site-summary',
			array(
				'label'               => __( 'Read ODEI Site Summary', 'odei-studio' ),
				'description'         => __( 'Returns a bounded, read-only technical summary of this WordPress site and optional commerce integration readiness.', 'odei-studio' ),
				'category'            => 'odei-site-intelligence',
				'input_schema'        => array(
					'type'       => 'object',
					'properties' => array(),
					'additionalProperties' => false,
				),
				'output_schema'       => array(
					'type'       => 'object',
					'properties' => array(
						'site_name'          => array( 'type' => 'string' ),
						'wordpress_version'  => array( 'type' => 'string' ),
						'php_version'        => array( 'type' => 'string' ),
						'is_multisite'       => array( 'type' => 'boolean' ),
						'active_plugin_count' => array( 'type' => 'integer' ),
						'woocommerce'        => array(
							'type'       => 'object',
							'properties' => array(
								'active'          => array( 'type' => 'boolean' ),
								'version'         => array( 'type' => 'string' ),
								'hpos_configured' => array( 'type' => 'boolean' ),
							),
							'required' => array( 'active', 'version', 'hpos_configured' ),
						),
					),
					'required' => array( 'site_name', 'wordpress_version', 'php_version', 'is_multisite', 'active_plugin_count', 'woocommerce' ),
				),
				'permission_callback' => static function (): bool {
					return current_user_can( 'manage_options' );
				},
				'execute_callback'    => static function (): array {
					return self::get_site_summary();
				},
				'meta'                => array(
					'show_in_rest' => true,
					'public'       => false,
					'mcp'          => array(
						'public' => false,
					),
				),
			)
		);
	}

	/**
	 * Register a read-only REST endpoint.
	 *
	 * @return void
	 */
	public static function register_rest_routes(): void {
		register_rest_route(
			'odei/v1',
			'/site-summary',
			array(
				'methods'             => WP_REST_Server::READABLE,
				'callback'            => static function (): WP_REST_Response {
					return new WP_REST_Response( self::get_site_summary(), 200 );
				},
				'permission_callback' => static function (): bool {
					return current_user_can( 'manage_options' );
				},
			)
		);
	}

	/**
	 * Detect whether WooCommerce is active without calling its APIs or reading commerce records.
	 *
	 * @return array{active: bool, version: string, hpos_configured: bool}
	 */
	public static function get_woocommerce_readiness(): array {
		$active_plugins = get_option( 'active_plugins', array() );
		$network_plugins = is_multisite() ? get_site_option( 'active_sitewide_plugins', array() ) : array();
		$active_plugins = is_array( $active_plugins ) ? $active_plugins : array();
		$network_plugins = is_array( $network_plugins ) ? array_keys( $network_plugins ) : array();
		$active = in_array( 'woocommerce/woocommerce.php', $active_plugins, true )
			|| in_array( 'woocommerce/woocommerce.php', $network_plugins, true );

		$hpos_setting = $active ? get_option( 'woocommerce_custom_orders_table_enabled', 'no' ) : 'no';

		return array(
			'active'          => $active,
			'version'         => $active && defined( 'WC_VERSION' ) ? sanitize_text_field( WC_VERSION ) : '',
			'hpos_configured' => $active && in_array( $hpos_setting, array( true, 1, '1', 'yes' ), true ),
		);
	}

	/**
	 * Return minimal site diagnostics. No content, users, secrets or URLs leave WordPress.
	 *
	 * @return array<string, mixed>
	 */
	public static function get_site_summary(): array {
		return array(
			'site_name'           => sanitize_text_field( get_bloginfo( 'name' ) ),
			'wordpress_version'   => sanitize_text_field( get_bloginfo( 'version' ) ),
			'php_version'         => PHP_VERSION,
			'is_multisite'        => is_multisite(),
			'active_plugin_count' => self::get_active_plugin_count(),
			'woocommerce'         => self::get_woocommerce_readiness(),
		);
	}

	/**
	 * Count active plugins for the current site, including network-activated plugins.
	 *
	 * @return int
	 */
	private static function get_active_plugin_count(): int {
		$active_plugins  = get_option( 'active_plugins', array() );
		$network_plugins = is_multisite() ? get_site_option( 'active_sitewide_plugins', array() ) : array();
		$active_plugins  = is_array( $active_plugins ) ? $active_plugins : array();
		$network_plugins = is_array( $network_plugins ) ? array_keys( $network_plugins ) : array();

		$plugin_files = array_merge( $active_plugins, $network_plugins );
		$plugin_files = array_filter(
			$plugin_files,
			static function ( $plugin_file ): bool {
				return is_string( $plugin_file ) && '' !== $plugin_file;
			}
		);

		return count( array_unique( $plugin_files ) );
	}
}

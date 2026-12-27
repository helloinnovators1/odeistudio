<?php
/**
 * Lightweight smoke tests for the ODEI WordPress connector.
 *
 * Run with: php tests/plugin-smoke.php
 *
 * @package ODEIStudio
 */

define( 'ABSPATH', __DIR__ . '/' );

final class WP_REST_Server {
	const READABLE = 'GET';
}

final class WP_REST_Response {
	public $data;
	public $status;
	public function __construct( $data, $status = 200 ) {
		$this->data   = $data;
		$this->status = $status;
	}
}

$GLOBALS['odei_test_hooks']       = array();
$GLOBALS['odei_test_routes']      = array();
$GLOBALS['odei_test_abilities']   = array();
$GLOBALS['odei_test_categories']  = array();
$GLOBALS['odei_test_admin']       = false;
$GLOBALS['odei_test_site_name']   = 'ODEI Test Site';
$GLOBALS['odei_test_active_plugins'] = array( 'sample/sample.php', 'other/other.php' );
$GLOBALS['odei_test_multisite']   = false;
$GLOBALS['odei_test_site_options'] = array();
define( 'WC_VERSION', '10.5.0' );

function add_action( $hook, $callback ) {
	$GLOBALS['odei_test_hooks'][ $hook ][] = $callback;
}
function plugin_dir_path( $file ) {
	return dirname( $file ) . '/';
}
function __( $value, $domain = null ) {
	return $value;
}
function esc_html__( $value, $domain = null ) {
	return $value;
}
function esc_html( $value ) {
	return (string) $value;
}
function sanitize_text_field( $value ) {
	$value = (string) $value;
	$value = preg_replace( '@<(script|style)[^>]*?>.*?</\\1>@si', '', $value );
	return trim( strip_tags( $value ) );
}
function get_bloginfo( $field ) {
	return 'name' === $field ? $GLOBALS['odei_test_site_name'] : '6.9';
}
function get_option( $key, $default = false ) {
	return 'active_plugins' === $key ? $GLOBALS['odei_test_active_plugins'] : ( array_key_exists( $key, $GLOBALS['odei_test_site_options'] ) ? $GLOBALS['odei_test_site_options'][ $key ] : $default );
}
function get_site_option( $key, $default = false ) {
	return array_key_exists( $key, $GLOBALS['odei_test_site_options'] ) ? $GLOBALS['odei_test_site_options'][ $key ] : $default;
}
function is_multisite() {
	return $GLOBALS['odei_test_multisite'];
}
function current_user_can( $capability ) {
	return 'manage_options' === $capability && $GLOBALS['odei_test_admin'];
}
function register_rest_route( $namespace, $route, $args ) {
	$GLOBALS['odei_test_routes'][ $namespace . $route ] = $args;
}
function rest_url( $path ) {
	return '/wp-json/' . $path;
}
function add_menu_page() {
	return true;
}
function wp_die( $message ) {
	throw new RuntimeException( $message );
}
function wp_register_ability_category( $slug, $args ) {
	$GLOBALS['odei_test_categories'][ $slug ] = $args;
}
function wp_register_ability( $name, $args ) {
	$GLOBALS['odei_test_abilities'][ $name ] = $args;
}

require dirname( __DIR__ ) . '/odei-studio.php';

function odei_assert( $condition, $message ) {
	if ( ! $condition ) {
		fwrite( STDERR, "FAIL: " . $message . PHP_EOL );
		exit( 1 );
	}
}

foreach ( $GLOBALS['odei_test_hooks']['plugins_loaded'] as $callback ) {
	$callback();
}
odei_assert( isset( $GLOBALS['odei_test_hooks']['rest_api_init'] ), 'REST route hook registered' );
foreach ( $GLOBALS['odei_test_hooks']['rest_api_init'] as $callback ) {
	$callback();
}
$route = $GLOBALS['odei_test_routes']['odei/v1/site-summary'] ?? null;
odei_assert( is_array( $route ), 'site summary REST route registered' );
odei_assert( 'GET' === $route['methods'], 'site summary route is read-only GET' );
$GLOBALS['odei_test_admin'] = false;
odei_assert( false === call_user_func( $route['permission_callback'] ), 'unauthorized caller denied' );
$GLOBALS['odei_test_admin'] = true;
odei_assert( true === call_user_func( $route['permission_callback'] ), 'administrator permitted' );
$response = call_user_func( $route['callback'] );
odei_assert( $response instanceof WP_REST_Response, 'route returns REST response' );
odei_assert( 200 === $response->status, 'route success status' );
odei_assert( 'ODEI Test Site' === $response->data['site_name'], 'site name returned' );
odei_assert( 2 === $response->data['active_plugin_count'], 'only plugin count returned' );

odei_assert(
    array( 'site_name', 'wordpress_version', 'php_version', 'is_multisite', 'active_plugin_count', 'woocommerce' ) === array_keys( $response->data ),
    'site summary exposes only the documented bounded diagnostic fields'
);
odei_assert(
    array( 'active', 'version', 'hpos_configured' ) === array_keys( $response->data['woocommerce'] ),
    'commerce summary exposes readiness metadata only'
);
odei_assert(
    ! isset( $response->data['site_url'] )
        && ! isset( $response->data['users'] )
        && ! isset( $response->data['orders'] )
        && ! isset( $response->data['customer_data'] ),
    'site summary never exposes site URLs, users, orders or customer records'
);
odei_assert( false === $response->data['is_multisite'], 'multisite flag returned' );
odei_assert( false === $response->data['woocommerce']['active'], 'WooCommerce is optional and absent by default' );
odei_assert( '' === $response->data['woocommerce']['version'], 'inactive WooCommerce version is not disclosed' );
odei_assert( false === $response->data['woocommerce']['hpos_configured'], 'inactive WooCommerce cannot report HPOS as enabled' );

$GLOBALS['odei_test_active_plugins'][] = 'woocommerce/woocommerce.php';
$GLOBALS['odei_test_site_options']['woocommerce_custom_orders_table_enabled'] = 'yes';
$woocommerce_summary = ODEI_Site_Intelligence::get_site_summary()['woocommerce'];
odei_assert( true === $woocommerce_summary['active'], 'site-active WooCommerce is detected' );
odei_assert( '10.5.0' === $woocommerce_summary['version'], 'WooCommerce version is reported only when active' );
odei_assert( true === $woocommerce_summary['hpos_configured'], 'HPOS setting is detected without reading order data' );

$GLOBALS['odei_test_active_plugins'] = array( 'sample/sample.php' );
$GLOBALS['odei_test_multisite'] = true;
$GLOBALS['odei_test_site_options']['active_sitewide_plugins'] = array( 'woocommerce/woocommerce.php' => 1700000000 );
$GLOBALS['odei_test_site_options']['woocommerce_custom_orders_table_enabled'] = 'no';
$network_commerce = ODEI_Site_Intelligence::get_woocommerce_readiness();
odei_assert( true === $network_commerce['active'], 'network-active WooCommerce is detected in multisite' );
odei_assert( false === $network_commerce['hpos_configured'], 'disabled HPOS is reported accurately' );
$network_summary = ODEI_Site_Intelligence::get_site_summary();
odei_assert( 2 === $network_summary['active_plugin_count'], 'multisite plugin count includes network-active plugins' );
$GLOBALS['odei_test_site_options']['active_sitewide_plugins'] = array();
$GLOBALS['odei_test_multisite'] = false;

foreach ( $GLOBALS['odei_test_hooks']['wp_abilities_api_categories_init'] as $callback ) {
	$callback();
}
foreach ( $GLOBALS['odei_test_hooks']['wp_abilities_api_init'] as $callback ) {
	$callback();
}
odei_assert( isset( $GLOBALS['odei_test_categories']['odei-site-intelligence'] ), 'Abilities API category registered when available' );
$ability = $GLOBALS['odei_test_abilities']['odei/site-summary'] ?? null;
odei_assert( is_array( $ability ), 'read-only site summary ability registered when available' );
odei_assert( isset( $ability['output_schema']['properties']['woocommerce'] ), 'Ability schema describes optional commerce readiness' );
 $GLOBALS['odei_test_admin'] = false;
odei_assert( false === call_user_func( $ability['permission_callback'] ), 'ability denies non-administrator' );
$GLOBALS['odei_test_admin'] = true;
odei_assert( true === call_user_func( $ability['permission_callback'] ), 'ability permits administrator' );
odei_assert( is_array( call_user_func( $ability['execute_callback'] ) ), 'ability returns a structured summary' );
odei_assert( false === $ability['meta']['public'], 'ability explicitly disables general public exposure' );
odei_assert( false === $ability['meta']['mcp']['public'], 'ability explicitly disables MCP exposure' );


$GLOBALS['odei_test_site_name'] = '<script>alert(1)</script> ODEI Site ';
$GLOBALS['odei_test_active_plugins'] = 'invalid-option-shape';
$GLOBALS['odei_test_multisite'] = true;
$defensive_summary = ODEI_Site_Intelligence::get_site_summary();
odei_assert( 'ODEI Site' === $defensive_summary['site_name'], 'site name is sanitized before returning diagnostics' );
odei_assert( 0 === $defensive_summary['active_plugin_count'], 'malformed active plugin option returns a safe zero count' );
odei_assert( true === $defensive_summary['is_multisite'], 'multisite state is reported as a boolean' );
$GLOBALS['odei_test_site_name'] = 'ODEI Test Site';
$GLOBALS['odei_test_active_plugins'] = array( 'sample/sample.php', 'other/other.php' );
$GLOBALS['odei_test_multisite'] = false;

// HPOS readiness accepts only the documented affirmative option values.
$GLOBALS['odei_test_active_plugins'] = array( 'woocommerce/woocommerce.php' );
$GLOBALS['odei_test_multisite'] = false;
foreach ( array( true, 1, '1', 'yes' ) as $enabled_value ) {
    $GLOBALS['odei_test_site_options']['woocommerce_custom_orders_table_enabled'] = $enabled_value;
    $hpos_summary = ODEI_Site_Intelligence::get_woocommerce_readiness();
    odei_assert( true === $hpos_summary['active'], 'WooCommerce is detected for an active plugin' );
    odei_assert( true === $hpos_summary['hpos_configured'], 'supported affirmative HPOS option is recognized' );
}
foreach ( array( false, 0, '0', 'no', 'true', 'on', 'YES', array( 'yes' ) ) as $disabled_value ) {
    $GLOBALS['odei_test_site_options']['woocommerce_custom_orders_table_enabled'] = $disabled_value;
    $hpos_summary = ODEI_Site_Intelligence::get_woocommerce_readiness();
    odei_assert( false === $hpos_summary['hpos_configured'], 'unknown or negative HPOS option is not treated as enabled' );
}
// Malformed multisite network activation metadata must not produce a false positive.
$GLOBALS['odei_test_active_plugins'] = array( 'sample/sample.php' );
$GLOBALS['odei_test_multisite'] = true;
$GLOBALS['odei_test_site_options']['active_sitewide_plugins'] = 'invalid-option-shape';
$malformed_network = ODEI_Site_Intelligence::get_woocommerce_readiness();
odei_assert( false === $malformed_network['active'], 'malformed network activation metadata fails closed' );
$GLOBALS['odei_test_site_options']['active_sitewide_plugins'] = array();
$GLOBALS['odei_test_multisite'] = false;
$GLOBALS['odei_test_active_plugins'] = array( 'sample/sample.php', 'other/other.php' );
$GLOBALS['odei_test_site_options']['woocommerce_custom_orders_table_enabled'] = 'no';

echo "ODEI WordPress connector smoke tests passed." . PHP_EOL;

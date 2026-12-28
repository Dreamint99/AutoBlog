<?php
/* Site hardening (Dec 2026): XML-RPC off, login throttle, no username listing, no file editor in wp-admin. */
if ( defined( 'XMLRPC_REQUEST' ) && XMLRPC_REQUEST ) {
	status_header( 403 );
	exit( 'XML-RPC is disabled.' );
}
add_filter( 'xmlrpc_enabled', '__return_false' );
if ( ! defined( 'DISALLOW_FILE_EDIT' ) ) define( 'DISALLOW_FILE_EDIT', true );

/* 6 wrong passwords from one address = 15 minutes lock for that address only. */
if ( ! function_exists( 'pi_hd_key' ) ) {
	function pi_hd_key() { return 'pi_hd_' . md5( isset( $_SERVER['REMOTE_ADDR'] ) ? $_SERVER['REMOTE_ADDR'] : '' ); }
}
add_filter( 'authenticate', function ( $user, $name ) {
	if ( '' !== (string) $name && (int) get_transient( pi_hd_key() ) >= 6 ) return new WP_Error( 'pi_locked', 'Too many tries. Please wait 15 minutes.' );
	return $user;
}, 99, 2 );
add_action( 'wp_login_failed', function ( $name, $error = null ) {
	if ( is_wp_error( $error ) && 'pi_locked' === $error->get_error_code() ) return;
	set_transient( pi_hd_key(), (int) get_transient( pi_hd_key() ) + 1, 15 * MINUTE_IN_SECONDS );
}, 10, 2 );
add_action( 'wp_login', function () { delete_transient( pi_hd_key() ); } );
add_filter( 'login_errors', function ( $m ) { return false !== strpos( $m, 'Too many tries' ) ? $m : 'Wrong username or password.'; } );

/* Do not list usernames to visitors. */
add_filter( 'rest_request_before_callbacks', function ( $response, $handler, $request ) {
	if ( ! is_wp_error( $response ) && preg_match( '#^/wp/v2/users(/|$)#i', (string) $request->get_route() ) && ! is_user_logged_in() ) return new WP_Error( 'rest_forbidden', 'Not allowed.', array( 'status' => 401 ) );
	return $response;
}, 1, 3 );
add_action( 'init', function () {
	if ( ! is_admin() && ! is_user_logged_in() && isset( $_GET['author'] ) ) { wp_safe_redirect( home_url( '/' ), 302 ); exit; }
}, 1 );
add_filter( 'wp_sitemaps_add_provider', function ( $p, $n ) { return 'users' === $n ? false : $p; }, 10, 2 );
remove_action( 'wp_head', 'wp_generator' );

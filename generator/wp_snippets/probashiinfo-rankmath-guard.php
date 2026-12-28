<?php
/* Rank Math REST guard (Dec 2026). Rank Math < 1.0.271.1 lets anyone change the home title/description
   (CVE-2025-12714). Every write to rankmath/v1 now needs a logged-in editor, and the home settings
   (objectID 0) need an administrator. Keep it even after Rank Math is updated. */
if ( ! defined( 'PI_RMG_VER' ) ) define( 'PI_RMG_VER', '1' );
add_filter( 'rest_request_before_callbacks', function ( $response, $handler, $request ) {
	if ( is_wp_error( $response ) || ! preg_match( '#^/rankmath/v1(/|$)#i', (string) $request->get_route() ) ) return $response;
	if ( in_array( $request->get_method(), array( 'GET', 'HEAD', 'OPTIONS' ), true ) ) return $response;
	$ok = current_user_can( 'edit_posts' );
	if ( $ok && preg_match( '#/updateMeta/?$#i', $request->get_route() ) && ! absint( $request->get_param( 'objectID' ) ) ) $ok = current_user_can( 'manage_options' );
	return $ok ? $response : new WP_Error( 'pi_rm_guard', 'Not allowed.', array( 'status' => is_user_logged_in() ? 403 : 401 ) );
}, 1, 3 );
add_action( 'init', function () {
	if ( get_option( 'pi_rmg_purged' ) !== PI_RMG_VER ) {
		update_option( 'pi_rmg_purged', PI_RMG_VER, false );
		do_action( 'litespeed_purge_all' );
	}
}, 99 );

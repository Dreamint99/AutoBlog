<?php
/**
 * Probashiinfo sitemap refresh (2026-11-30)
 *
 * Problem: Rank Math post sitemaps were stuck at lastmod 2026-11-25, so posts
 * published after that (Brunei, Russia, Latvia, Malta cost articles) were
 * missing from post-sitemap*.xml.
 *
 * 1. Clears Rank Math's sitemap storage once (option pi_sitemap_refresh).
 * 2. Clears the post sitemap storage whenever a post is newly published.
 *
 * Does not touch post content, slugs, titles, meta or robots settings.
 * Roll back: deactivate this snippet (Rank Math rebuilds its own cache).
 */
if ( ! defined( 'ABSPATH' ) ) {
	return;
}

add_action( 'init', function () {
	if ( get_option( 'pi_sitemap_refresh' ) === '2026-11-30' ) {
		return;
	}
	update_option( 'pi_sitemap_refresh', '2026-11-30', false );
	if ( class_exists( '\RankMath\Sitemap\Cache' ) ) {
		\RankMath\Sitemap\Cache::invalidate_storage();
	}
}, 99 );

add_action( 'transition_post_status', function ( $new_status, $old_status, $post ) {
	if ( 'publish' !== $new_status || 'publish' === $old_status || ! $post || 'post' !== $post->post_type ) {
		return;
	}
	if ( class_exists( '\RankMath\Sitemap\Cache' ) ) {
		\RankMath\Sitemap\Cache::invalidate_storage( 'post' );
	}
}, 10, 3 );

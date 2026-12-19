<?php
/* KeTumi (ketumi.chat) invite on probashiinfo.com (Code Snippets, front-end).
   One small, quiet card at the end of the article body on single posts only. Not a popup.
   Works with the custom app front end (probashiinfo-app.php) and with the old theme: both run the_content
   inside the loop. Colours copied from the live skin (light grey box like the embassy box, dark button).
   The utm tags let KeTumi's admin page count visits from here. Remove = deactivate this snippet. */

if ( ! defined( 'KT_PI_VERSION' ) ) define( 'KT_PI_VERSION', '1' );

// LiteSpeed keeps pages for 7 days: clear the page cache once per version so the card shows at once.
add_action( 'init', function () {
	if ( get_option( 'kt_pi_purged' ) === KT_PI_VERSION ) return;
	update_option( 'kt_pi_purged', KT_PI_VERSION, false );
	do_action( 'litespeed_purge_all' );
} );

function kt_pi_url() {
	return 'https://ketumi.chat/?utm_source=probashiinfo&utm_medium=article_end';
}

add_action( 'wp_head', function () {
	if ( ! is_singular( 'post' ) ) return; ?>
<style id="kt-pi-css">
.kt-pi{margin:26px 0 8px;padding:16px;border:1px solid #e9e7ec;border-radius:14px;background:#f4f3f6;color:#17131b;font-family:"Noto Sans Bengali","Hind Siliguri",system-ui,sans-serif}
.kt-pi .kt-k{display:block;margin:0 0 2px;font-size:13px;font-weight:600;line-height:1.5;color:#6f6976}
.kt-pi .kt-t{display:block;margin:0;font-size:18px;font-weight:800;line-height:1.4;color:#17131b}
.kt-pi .kt-p{display:block;margin:4px 0 12px;font-size:15px;line-height:1.6;color:#4a4450}
.kt-pi a.kt-b{display:flex;align-items:center;justify-content:center;min-height:44px;padding:0 18px;border-radius:12px;background:#17131b;color:#fff!important;font-size:15px;font-weight:700;line-height:1;text-decoration:none!important}
.kt-pi a.kt-b:hover{background:#2c2632}
.kt-pi a.kt-b:focus-visible{outline:2px solid #17131b;outline-offset:2px}
@media(min-width:600px){.kt-pi{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:6px 18px;align-items:center}.kt-pi .kt-p{margin-bottom:0}.kt-pi a.kt-b{grid-column:2;grid-row:1/4}}
</style>
<?php } );

add_filter( 'the_content', function ( $content ) {
	if ( ! is_singular( 'post' ) || ! in_the_loop() || ! is_main_query() ) return $content;
	if ( false !== strpos( $content, 'class="kt-pi"' ) ) return $content;
	return $content . '<aside class="kt-pi" aria-label="কে তুমি">'
		. '<span class="kt-k">কে তুমি (KeTumi)</span>'
		. '<b class="kt-t">প্রবাসে একা লাগে?</b>'
		. '<span class="kt-p">দেশের মানুষের সাথে নাম ছাড়া গল্প করুন। অ্যাকাউন্ট লাগে না, একদম ফ্রি।</span>'
		. '<a class="kt-b" href="' . esc_url( kt_pi_url() ) . '" target="_blank" rel="noopener nofollow">গল্প শুরু করুন</a>'
		. '</aside>';
}, 30 );

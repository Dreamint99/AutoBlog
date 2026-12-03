<?php
/**
 * Probashiinfo embassy directory links (2026-12-03)
 *
 * Adds a "দূতাবাস" item to the custom primary nav (cat2), mobile drawer and
 * footer, a homepage quick-link to /embassy/, and a short Bengali line on
 * matching country visa/work-permit posts pointing at the right embassy page.
 *
 * Does not edit post content in the database, slugs, titles, or the app
 * embassy data file. Deactivate this snippet and purge LiteSpeed to roll back.
 */
if ( ! defined( 'ABSPATH' ) ) {
	return;
}

define( 'PI_EMB_LINKS_VER', '1' );

add_action( 'init', 'pi_emb_links_purge_once', 20 );
function pi_emb_links_purge_once() {
	if ( get_option( 'pi_emb_links_purged' ) !== PI_EMB_LINKS_VER ) {
		update_option( 'pi_emb_links_purged', PI_EMB_LINKS_VER, false );
		do_action( 'litespeed_purge_all' );
	}
}

add_action( 'rest_api_init', function () {
	register_rest_route( 'pi-emb/v1', '/purge', array(
		'methods'             => 'POST',
		'permission_callback' => function () { return current_user_can( 'manage_options' ); },
		'callback'            => function () {
			do_action( 'litespeed_purge_all' );
			return array( 'purged' => 1, 'ver' => PI_EMB_LINKS_VER );
		},
	) );
} );

add_action( 'template_redirect', 'pi_emb_links_buffer', 0 );
function pi_emb_links_buffer() {
	if ( is_admin() || wp_doing_ajax() || wp_doing_cron() || is_feed() ) {
		return;
	}
	if ( defined( 'REST_REQUEST' ) && REST_REQUEST ) {
		return;
	}
	if ( is_robots() || is_trackback() ) {
		return;
	}
	ob_start( 'pi_emb_links_filter_html' );
}

add_filter( 'the_content', 'pi_emb_links_append_content', 20 );

function pi_emb_url( $path = '/embassy/' ) {
	$path = '/' . ltrim( $path, '/' );
	if ( substr( $path, -1 ) !== '/' ) {
		$path .= '/';
	}
	return home_url( $path );
}

function pi_emb_item_html( $current = false ) {
	$on = $current ? ' class="on"' : '';
	return '<a href="' . esc_url( pi_emb_url( '/embassy/' ) ) . '"' . $on . ' data-pi-emb="nav">দূতাবাস</a>';
}

function pi_emb_is_section() {
	$path = wp_parse_url( $_SERVER['REQUEST_URI'] ?? '', PHP_URL_PATH );
	return is_string( $path ) && preg_match( '#^/embassy(/|$)#', $path );
}

function pi_emb_links_filter_html( $html ) {
	if ( ! is_string( $html ) || $html === '' || strpos( $html, 'hdr2' ) === false ) {
		return $html;
	}
	// Already injected (cached page served after a previous run, or nested buffer).
	if ( strpos( $html, 'data-pi-emb="nav"' ) !== false ) {
		return $html;
	}

	$item = pi_emb_item_html( pi_emb_is_section() );

	// Primary category bar: after ভিসা if present, otherwise after হোম.
	$html = pi_emb_insert_after_visa_or_home( $html, '<nav class="cat2"', '</nav>', $item, false );

	// Mobile drawer subject list.
	$html = pi_emb_insert_after_visa_or_home( $html, '<nav class="drw-c">', '</nav>', $item, true );

	// Footer: first item under "প্রবাসীদের জন্য".
	if ( strpos( $html, 'data-pi-emb="footer"' ) === false ) {
		$ft = '<li data-pi-emb="footer"><a href="' . esc_url( pi_emb_url( '/embassy/' ) ) . '">দূতাবাস তালিকা</a></li>';
		$html = preg_replace( '#(<div><h4>প্রবাসীদের জন্য</h4><ul>)#u', '$1' . $ft, $html, 1 );
	}

	// Homepage quick-link (full-width strip; do not add a 13th v7svc tile).
	if ( is_front_page() && ! is_paged() && strpos( $html, 'data-pi-emb="home"' ) === false && strpos( $html, 'class="v7svc"' ) !== false ) {
		$cta  = '<a class="pi-emb-cta" data-pi-emb="home" href="' . esc_url( pi_emb_url( '/embassy/' ) ) . '">';
		$cta .= '<span class="ic" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M4 20h16M6 20V10l6-4 6 4v10M10 20v-5h4v5"/></svg></span>';
		$cta .= '<span class="tx"><b>দূতাবাস তালিকা</b><small>বিদেশে বাংলাদেশ দূতাবাসের ঠিকানা, ফোন ও হটলাইন</small></span>';
		$cta .= '<span class="go">দেখুন →</span></a>';
		$html = preg_replace( '#(<div class="v7svc">.*?</div>)#su', '$1' . $cta, $html, 1 );
	}

	// FAQ mention of embassy (homepage and wherever the exact sentence appears).
	$faq_from = 'সংশ্লিষ্ট দেশের বাংলাদেশ দূতাবাস বা কনস্যুলেটের মাধ্যমে';
	$faq_to   = 'সংশ্লিষ্ট দেশের <a href="' . esc_url( pi_emb_url( '/embassy/' ) ) . '">বাংলাদেশ দূতাবাস বা কনস্যুলেটের</a> মাধ্যমে';
	if ( strpos( $html, $faq_from ) !== false && strpos( $html, $faq_to ) === false ) {
		$html = str_replace( $faq_from, $faq_to, $html );
	}

	// CSS once.
	if ( strpos( $html, 'id="pi-emb-links"' ) === false ) {
		$css  = '<style id="pi-emb-links">'
			. '.pi-emb-cta{display:flex;align-items:center;gap:14px;margin-top:14px;padding:14px 18px;background:#fff;border:1px solid var(--line,#e2e8f1);border-radius:18px;color:var(--ink,#0f1f38)!important;box-shadow:var(--sh,0 1px 2px rgba(10,40,90,.06))}'
			. '.pi-emb-cta .ic{flex:none;width:44px;height:44px;border-radius:14px;display:grid;place-items:center;background:var(--bs,#e9f1fd);color:var(--b,#0b56c4)}'
			. '.pi-emb-cta .ic svg{width:24px;height:24px}'
			. '.pi-emb-cta .tx{flex:1;display:grid;gap:2px}'
			. '.pi-emb-cta b{font:700 16px/1.3 var(--head,inherit)}'
			. '.pi-emb-cta small{font-size:13px;color:var(--mut,#6a7a93);line-height:1.35}'
			. '.pi-emb-cta .go{flex:none;font:700 14px var(--head,inherit);color:var(--b,#0b56c4)}'
			. '.pi-emb-cta:hover{border-color:transparent;box-shadow:0 18px 34px -20px rgba(20,16,24,.45);transform:translateY(-2px)}'
			. '.pi-embassy-box{margin:22px 0 8px;padding:14px 16px;background:var(--bs,#e9f1fd);border:1px solid var(--line,#e2e8f1);border-radius:14px}'
			. '.pi-embassy-box p{margin:0;font-size:16px;line-height:1.6}'
			. '.pi-embassy-box a{color:var(--b,#0b56c4)!important;font-weight:700;text-decoration:underline}'
			. '</style>';
		if ( strpos( $html, '</head>' ) !== false ) {
			$html = str_replace( '</head>', $css . '</head>', $html );
		} else {
			$html = $css . $html;
		}
	}

	return $html;
}

function pi_emb_insert_after_visa_or_home( $html, $start_token, $end_token, $item, $allow_span ) {
	$start = strpos( $html, $start_token );
	if ( $start === false ) {
		return $html;
	}
	$end = strpos( $html, $end_token, $start );
	if ( $end === false ) {
		return $html;
	}
	$block = substr( $html, $start, $end - $start );
	if ( strpos( $block, '/embassy/' ) !== false ) {
		return $html;
	}

	$visa = $allow_span
		? '#(<a href="https://probashiinfo\.com/category/visa/"[^>]*>ভিসা(?:<span>[^<]*</span>)?</a>)#u'
		: '#(<a href="https://probashiinfo\.com/category/visa/"[^>]*>ভিসা</a>)#u';
	if ( preg_match( $visa, $block ) ) {
		$block = preg_replace( $visa, '$1' . $item, $block, 1 );
	} else {
		$home = $allow_span
			? '#(<a href="https://probashiinfo\.com/"[^>]*>🏠 হোম(?:<span>[^<]*</span>)?</a>)#u'
			: '#(<a href="https://probashiinfo\.com/"[^>]*>🏠 হোম</a>)#u';
		if ( ! preg_match( $home, $block ) ) {
			return $html;
		}
		$block = preg_replace( $home, '$1' . $item, $block, 1 );
	}
	return substr( $html, 0, $start ) . $block . substr( $html, $end );
}

function pi_emb_catalog() {
	static $data = null;
	if ( $data !== null ) {
		return $data;
	}
	$data = array(
		'countries' => array(
		array( 'bn' => 'আফগানিস্তান', 'slug' => 'afghanistan', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'Afghanistan', 'afghanistan', 'আফগানিস্তান' ) ),
		array( 'bn' => 'নেপাল', 'slug' => 'nepal-kathmandu', 'label' => 'কাঠমান্ডুতে বাংলাদেশ দূতাবাস', 'alias' => array( 'কাঠমান্ডু', 'Nepal', 'nepal', 'নেপাল' ) ),
		array( 'bn' => 'পাকিস্তান', 'slug' => 'pakistan-islamabad', 'label' => 'ইসলামাবাদে বাংলাদেশ হাইকমিশন', 'alias' => array( 'ইসলামাবাদ', 'পাকিস্তান', 'Pakistan', 'pakistan', 'করাচি' ) ),
		array( 'bn' => 'ভারত', 'slug' => 'india-new-delhi', 'label' => 'নয়াদিল্লিতে বাংলাদেশ হাইকমিশন', 'alias' => array( 'নয়াদিল্লি', 'চেন্নাই', 'মুম্বাই', 'কলকাতা', 'দিল্লি', 'India', 'india', 'ভারত' ) ),
		array( 'bn' => 'ভুটান', 'slug' => 'bhutan-thimphu', 'label' => 'থিম্পুতে বাংলাদেশ দূতাবাস', 'alias' => array( 'Bhutan', 'bhutan', 'ভুটান' ) ),
		array( 'bn' => 'মালদ্বীপ', 'slug' => 'maldives-male', 'label' => 'মালেতে বাংলাদেশ হাইকমিশন', 'alias' => array( 'Maldives', 'maldives', 'মালদ্বীপ' ) ),
		array( 'bn' => 'শ্রীলঙ্কা', 'slug' => 'sri-lanka-colombo', 'label' => 'কলম্বোতে বাংলাদেশ হাইকমিশন', 'alias' => array( 'Sri Lanka', 'sri lanka', 'sri-lanka', 'শ্রীলঙ্কা', 'শ্রীলংকা' ) ),
		array( 'bn' => 'ইন্দোনেশিয়া', 'slug' => 'indonesia-jakarta', 'label' => 'জাকার্তায় বাংলাদেশ দূতাবাস', 'alias' => array( 'ইন্দোনেশিয়া', 'ইন্দোনেশিয়া', 'Indonesia', 'indonesia' ) ),
		array( 'bn' => 'কম্বোডিয়া', 'slug' => 'cambodia', 'label' => 'দূতাবাস নেই — দায়িত্বে ব্যাংকক', 'alias' => array( 'কম্বোডিয়া', 'Cambodia', 'cambodia' ) ),
		array( 'bn' => 'থাইল্যান্ড', 'slug' => 'thailand-bangkok', 'label' => 'ব্যাংককে বাংলাদেশ দূতাবাস', 'alias' => array( 'থাইল্যান্ড', 'Thailand', 'thailand' ) ),
		array( 'bn' => 'পূর্ব তিমুর', 'slug' => 'timor-leste', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'Timor-Leste', 'timor-leste', 'পূর্ব তিমুর' ) ),
		array( 'bn' => 'ফিলিপাইন', 'slug' => 'philippines-manila', 'label' => 'ম্যানিলায় বাংলাদেশ দূতাবাস', 'alias' => array( 'Philippines', 'philippines', 'ফিলিপাইন' ) ),
		array( 'bn' => 'ব্রুনাই', 'slug' => 'brunei-bandar-seri-begawan', 'label' => 'বন্দর সেরি বেগাওয়ানে বাংলাদেশ হাইকমিশন', 'alias' => array( 'ব্রুনাই', 'Brunei', 'brunei' ) ),
		array( 'bn' => 'ভিয়েতনাম', 'slug' => 'vietnam-hanoi', 'label' => 'হ্যানয়ে বাংলাদেশ দূতাবাস', 'alias' => array( 'ভিয়েতনাম', 'ভিয়েতনাম', 'Vietnam', 'vietnam' ) ),
		array( 'bn' => 'মালয়েশিয়া', 'slug' => 'malaysia-kuala-lumpur', 'label' => 'কুয়ালালামপুরে বাংলাদেশ হাইকমিশন', 'alias' => array( 'কুয়ালালামপুর', 'মালয়েশিয়া', 'মালয়েশিয়া', 'Malaysia', 'malaysia' ) ),
		array( 'bn' => 'মিয়ানমার', 'slug' => 'myanmar-yangon', 'label' => 'ইয়াঙ্গুনে বাংলাদেশ দূতাবাস', 'alias' => array( 'মায়ানমার', 'মিয়ানমার', 'Myanmar', 'myanmar', 'বার্মা' ) ),
		array( 'bn' => 'লাওস', 'slug' => 'laos', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'Laos', 'laos', 'লাওস' ) ),
		array( 'bn' => 'সিঙ্গাপুর', 'slug' => 'singapore', 'label' => 'সিঙ্গাপুরে বাংলাদেশ হাইকমিশন', 'alias' => array( 'Singapore', 'singapore', 'সিঙ্গাপুর' ) ),
		array( 'bn' => 'অস্ট্রেলিয়া', 'slug' => 'australia-canberra', 'label' => 'ক্যানবেরায় বাংলাদেশ হাইকমিশন', 'alias' => array( 'অস্ট্রেলিয়া', 'অস্ট্রেলিয়া', 'Australia', 'australia', 'sydney', 'সিডনি' ) ),
		array( 'bn' => 'উত্তর কোরিয়া', 'slug' => 'north-korea', 'label' => 'দূতাবাস নেই — দায়িত্বে বেইজিং', 'alias' => array( 'উত্তর কোরিয়া', 'North Korea', 'north korea', 'north-korea' ) ),
		array( 'bn' => 'কিরিবাতি', 'slug' => 'kiribati', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'Kiribati', 'kiribati', 'কিরিবাতি' ) ),
		array( 'bn' => 'চীন', 'slug' => 'china-beijing', 'label' => 'বেইজিংয়ে বাংলাদেশ দূতাবাস', 'alias' => array( 'hong-kong', 'hongkong', 'beijing', 'China', 'china', 'হংকং', 'চীন' ) ),
		array( 'bn' => 'জাপান', 'slug' => 'japan-tokyo', 'label' => 'টোকিওতে বাংলাদেশ দূতাবাস', 'alias' => array( 'Japan', 'japan', 'জাপান' ) ),
		array( 'bn' => 'টুভালু', 'slug' => 'tuvalu', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'Tuvalu', 'tuvalu', 'টুভালু' ) ),
		array( 'bn' => 'টোঙ্গা', 'slug' => 'tonga', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'টোঙ্গা', 'Tonga', 'tonga' ) ),
		array( 'bn' => 'দক্ষিণ কোরিয়া', 'slug' => 'south-korea-seoul', 'label' => 'সিউলে বাংলাদেশ দূতাবাস', 'alias' => array( 'দক্ষিণ কোরিয়া', 'South Korea', 'south korea', 'south-korea', 'কোরিয়া', 'কোরিয়া', 'korea' ) ),
		array( 'bn' => 'নাউরু', 'slug' => 'nauru', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'Nauru', 'nauru', 'নাউরু' ) ),
		array( 'bn' => 'নিউজিল্যান্ড', 'slug' => 'new-zealand-wellington', 'label' => 'ওয়েলিংটনে বাংলাদেশ হাইকমিশন', 'alias' => array( 'নিউ জিল্যান্ড', 'নিউজিল্যান্ড', 'New Zealand', 'new zealand', 'new-zealand' ) ),
		array( 'bn' => 'পাপুয়া নিউগিনি', 'slug' => 'papua-new-guinea', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'Papua New Guinea', 'papua new guinea', 'papua-new-guinea', 'পাপুয়া নিউগিনি' ) ),
		array( 'bn' => 'পালাউ', 'slug' => 'palau', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'Palau', 'palau', 'পালাউ' ) ),
		array( 'bn' => 'ফিজি', 'slug' => 'fiji', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'Fiji', 'fiji', 'ফিজি' ) ),
		array( 'bn' => 'ভানুয়াতু', 'slug' => 'vanuatu', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'ভানুয়াতু', 'Vanuatu', 'vanuatu' ) ),
		array( 'bn' => 'মঙ্গোলিয়া', 'slug' => 'mongolia', 'label' => 'দূতাবাস নেই — দায়িত্বে বেইজিং', 'alias' => array( 'মঙ্গোলিয়া', 'Mongolia', 'mongolia' ) ),
		array( 'bn' => 'মাইক্রোনেশিয়া', 'slug' => 'micronesia', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'মাইক্রোনেশিয়া', 'Micronesia', 'micronesia' ) ),
		array( 'bn' => 'মার্শাল দ্বীপপুঞ্জ', 'slug' => 'marshall-islands', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'মার্শাল দ্বীপপুঞ্জ', 'Marshall Islands', 'marshall islands', 'marshall-islands' ) ),
		array( 'bn' => 'সলোমন দ্বীপপুঞ্জ', 'slug' => 'solomon-islands', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'সলোমন দ্বীপপুঞ্জ', 'Solomon Islands', 'solomon islands', 'solomon-islands' ) ),
		array( 'bn' => 'সামোয়া', 'slug' => 'samoa', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'সামোয়া', 'Samoa', 'samoa' ) ),
		array( 'bn' => 'ইয়েমেন', 'slug' => 'yemen', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'ইয়েমেন', 'ইয়েমেন', 'Yemen', 'yemen' ) ),
		array( 'bn' => 'ইরাক', 'slug' => 'iraq-baghdad', 'label' => 'বাগদাদে বাংলাদেশ দূতাবাস', 'alias' => array( 'Iraq', 'iraq', 'ইরাক' ) ),
		array( 'bn' => 'ইরান', 'slug' => 'iran-tehran', 'label' => 'তেহরানে বাংলাদেশ দূতাবাস', 'alias' => array( 'Iran', 'iran', 'ইরান' ) ),
		array( 'bn' => 'ইসরায়েল', 'slug' => 'israel', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'ইসরায়েল', 'ইসরায়েল', 'Israel', 'israel' ) ),
		array( 'bn' => 'ওমান', 'slug' => 'oman-muscat', 'label' => 'মাস্কাটে বাংলাদেশ দূতাবাস', 'alias' => array( 'মাস্কাট', 'muscat', 'Oman', 'oman', 'ওমান' ) ),
		array( 'bn' => 'কাতার', 'slug' => 'qatar-doha', 'label' => 'দোহায় বাংলাদেশ দূতাবাস', 'alias' => array( 'Qatar', 'qatar', 'কাতার', 'doha', 'দোহা' ) ),
		array( 'bn' => 'কুয়েত', 'slug' => 'kuwait-kuwait-city', 'label' => 'কুয়েতে বাংলাদেশ দূতাবাস', 'alias' => array( 'Kuwait', 'kuwait', 'কুয়েত', 'কুয়েত' ) ),
		array( 'bn' => 'জর্ডান', 'slug' => 'jordan-amman', 'label' => 'আম্মানে বাংলাদেশ দূতাবাস', 'alias' => array( 'Jordan', 'jordan', 'জর্ডান' ) ),
		array( 'bn' => 'ফিলিস্তিন', 'slug' => 'palestine', 'label' => 'দূতাবাস নেই — দায়িত্বে আম্মান', 'alias' => array( 'Palestine', 'palestine', 'ফিলিস্তিন' ) ),
		array( 'bn' => 'বাহরাইন', 'slug' => 'bahrain-manama', 'label' => 'মানামায় বাংলাদেশ দূতাবাস', 'alias' => array( 'Bahrain', 'bahrain', 'বাহরাইন' ) ),
		array( 'bn' => 'লেবানন', 'slug' => 'lebanon-beirut', 'label' => 'বৈরুতে বাংলাদেশ দূতাবাস', 'alias' => array( 'Lebanon', 'lebanon', 'লেবানন' ) ),
		array( 'bn' => 'সংযুক্ত আরব আমিরাত', 'slug' => 'uae-abu-dhabi', 'label' => 'আবুধাবিতে বাংলাদেশ দূতাবাস', 'alias' => array( 'United Arab Emirates', 'united arab emirates', 'united-arab-emirates', 'সংযুক্ত আরব আমিরাত', 'abu-dhabi', 'abudhabi', 'আবু ধাবি', 'আবুধাবি', 'আমিরাত', 'dubai', 'দুবাই', 'uae' ) ),
		array( 'bn' => 'সিরিয়া', 'slug' => 'syria', 'label' => 'দূতাবাস নেই — দায়িত্বে আম্মান', 'alias' => array( 'সিরিয়া', 'Syria', 'syria' ) ),
		array( 'bn' => 'সৌদি আরব', 'slug' => 'saudi-arabia-riyadh', 'label' => 'রিয়াদে বাংলাদেশ দূতাবাস', 'alias' => array( 'Saudi Arabia', 'saudi arabia', 'saudi-arabia', 'সৌদি আরব', 'jeddah', 'riyadh', 'জেদ্দা', 'রিয়াদ', 'saudi', 'রিয়াদ', 'সৌদি', 'ksa' ) ),
		array( 'bn' => 'অস্ট্রিয়া', 'slug' => 'austria-vienna', 'label' => 'ভিয়েনায় বাংলাদেশ দূতাবাস', 'alias' => array( 'অস্ট্রিয়া', 'অস্ট্রিয়া', 'Austria', 'austria' ) ),
		array( 'bn' => 'অ্যান্ডোরা', 'slug' => 'andorra', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'অ্যান্ডোরা', 'Andorra', 'andorra' ) ),
		array( 'bn' => 'আইসল্যান্ড', 'slug' => 'iceland', 'label' => 'দূতাবাস নেই — দায়িত্বে কোপেনহেগেন', 'alias' => array( 'আইসল্যান্ড', 'Iceland', 'iceland' ) ),
		array( 'bn' => 'আয়ারল্যান্ড', 'slug' => 'ireland-dublin', 'label' => 'ডাবলিনে বাংলাদেশ দূতাবাস', 'alias' => array( 'আয়ারল্যান্ড', 'আয়ারল্যান্ড', 'Ireland', 'ireland' ) ),
		array( 'bn' => 'আলবেনিয়া', 'slug' => 'albania', 'label' => 'দূতাবাস নেই — দায়িত্বে এথেন্স', 'alias' => array( 'আলবেনিয়া', 'Albania', 'albania' ) ),
		array( 'bn' => 'ইতালি', 'slug' => 'italy-rome', 'label' => 'রোমে বাংলাদেশ দূতাবাস', 'alias' => array( 'rome-italy', 'Italy', 'italy', 'milan', 'ইটালি', 'ইতালি', 'মিলান', 'rome' ) ),
		array( 'bn' => 'উত্তর মেসিডোনিয়া', 'slug' => 'north-macedonia', 'label' => 'দূতাবাস নেই — দায়িত্বে বুখারেস্ট', 'alias' => array( 'উত্তর মেসিডোনিয়া', 'North Macedonia', 'north macedonia', 'north-macedonia' ) ),
		array( 'bn' => 'এস্তোনিয়া', 'slug' => 'estonia', 'label' => 'দূতাবাস নেই — দায়িত্বে কোপেনহেগেন', 'alias' => array( 'এস্তোনিয়া', 'Estonia', 'estonia' ) ),
		array( 'bn' => 'ক্রোয়েশিয়া', 'slug' => 'croatia', 'label' => 'দূতাবাস নেই — দায়িত্বে দ্য হেগ', 'alias' => array( 'ক্রোয়েশিয়া', 'ক্রোয়েশিয়া', 'ক্রোয়েশিয়া', 'Croatia', 'croatia' ) ),
		array( 'bn' => 'গ্রিস', 'slug' => 'greece-athens', 'label' => 'এথেন্সে বাংলাদেশ দূতাবাস', 'alias' => array( 'Greece', 'greece', 'গ্রিস', 'গ্রীস' ) ),
		array( 'bn' => 'চেক প্রজাতন্ত্র', 'slug' => 'czech-republic', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'চেক প্রজাতন্ত্র', 'Czech Republic', 'czech republic', 'czech-republic' ) ),
		array( 'bn' => 'জার্মানি', 'slug' => 'germany-berlin', 'label' => 'বার্লিনে বাংলাদেশ দূতাবাস', 'alias' => array( 'জার্মানীর', 'জার্মানি', 'Germany', 'germany' ) ),
		array( 'bn' => 'ডেনমার্ক', 'slug' => 'denmark-copenhagen', 'label' => 'কোপেনহেগেনে বাংলাদেশ দূতাবাস', 'alias' => array( 'ডেনমার্ক', 'Denmark', 'denmark' ) ),
		array( 'bn' => 'নরওয়ে', 'slug' => 'norway', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'Norway', 'norway', 'নরওয়ে', 'নরওয়ে' ) ),
		array( 'bn' => 'নেদারল্যান্ডস', 'slug' => 'netherlands-the-hague', 'label' => 'দ্য হেগে বাংলাদেশ দূতাবাস', 'alias' => array( 'নেদারল্যান্ডস', 'নেদারল্যান্ড', 'Netherlands', 'netherlands', 'হল্যান্ড' ) ),
		array( 'bn' => 'পর্তুগাল', 'slug' => 'portugal-lisbon', 'label' => 'লিসবনে বাংলাদেশ দূতাবাস', 'alias' => array( 'পোর্টুগাল', 'Portugal', 'portugal', 'পর্তুগাল' ) ),
		array( 'bn' => 'ফিনল্যান্ড', 'slug' => 'finland', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'ফিনল্যান্ড', 'Finland', 'finland' ) ),
		array( 'bn' => 'ফ্রান্স', 'slug' => 'france-paris', 'label' => 'প্যারিসে বাংলাদেশ দূতাবাস', 'alias' => array( 'ফ্রান্স', 'France', 'france' ) ),
		array( 'bn' => 'বসনিয়া ও হার্জেগোভিনা', 'slug' => 'bosnia-and-herzegovina', 'label' => 'দূতাবাস নেই — দায়িত্বে দ্য হেগ', 'alias' => array( 'Bosnia and Herzegovina', 'bosnia and herzegovina', 'bosnia-and-herzegovina', 'বসনিয়া ও হার্জেগোভিনা', 'বসনিয়া', 'bosnia', 'বসনিয়া' ) ),
		array( 'bn' => 'বুলগেরিয়া', 'slug' => 'bulgaria', 'label' => 'দূতাবাস নেই — দায়িত্বে বুখারেস্ট', 'alias' => array( 'বুলগারিয়া', 'বুলগেরিয়া', 'বুলগেরিয়া', 'Bulgaria', 'bulgaria' ) ),
		array( 'bn' => 'বেলজিয়াম', 'slug' => 'belgium-brussels', 'label' => 'ব্রাসেলসে বাংলাদেশ দূতাবাস', 'alias' => array( 'বেলজিয়াম', 'বেলজিয়াম', 'Belgium', 'belgium' ) ),
		array( 'bn' => 'মন্টিনিগ্রো', 'slug' => 'montenegro', 'label' => 'দূতাবাস নেই — দায়িত্বে রোম', 'alias' => array( 'মন্টিনিগ্রো', 'Montenegro', 'montenegro' ) ),
		array( 'bn' => 'মাল্টা', 'slug' => 'malta', 'label' => 'দূতাবাস নেই — দায়িত্বে এথেন্স', 'alias' => array( 'মাল্টা', 'Malta', 'malta' ) ),
		array( 'bn' => 'মোনাকো', 'slug' => 'monaco', 'label' => 'দূতাবাস নেই — দায়িত্বে প্যারিস', 'alias' => array( 'Monaco', 'monaco', 'মোনাকো' ) ),
		array( 'bn' => 'যুক্তরাজ্য', 'slug' => 'uk-london', 'label' => 'লন্ডনে বাংলাদেশ হাইকমিশন', 'alias' => array( 'United Kingdom', 'united kingdom', 'united-kingdom', 'যুক্তরাজ্য', 'ইংল্যান্ড', 'britain', 'england', 'ব্রিটেন', 'london', 'ইউকে', 'uk' ) ),
		array( 'bn' => 'লাটভিয়া', 'slug' => 'latvia', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'লাটভিয়া', 'লাতভিয়া', 'লাতভিয়া', 'Latvia', 'latvia' ) ),
		array( 'bn' => 'লিথুয়ানিয়া', 'slug' => 'lithuania', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'লিথুয়ানিয়া', 'লিথুয়েনিয়া', 'লিথুয়েনিয়া', 'Lithuania', 'lithuania' ) ),
		array( 'bn' => 'লিশটেনস্টাইন', 'slug' => 'liechtenstein', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'Liechtenstein', 'liechtenstein', 'লিশটেনস্টাইন' ) ),
		array( 'bn' => 'লুক্সেমবার্গ', 'slug' => 'luxembourg', 'label' => 'দূতাবাস নেই — দায়িত্বে ব্রাসেলস', 'alias' => array( 'লুক্সেমবার্গ', 'Luxembourg', 'luxembourg' ) ),
		array( 'bn' => 'সাইপ্রাস', 'slug' => 'cyprus', 'label' => 'দূতাবাস নেই — দায়িত্বে বৈরুত', 'alias' => array( 'সাইপ্রাস', 'Cyprus', 'cyprus' ) ),
		array( 'bn' => 'সান মারিনো', 'slug' => 'san-marino', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'San Marino', 'san marino', 'san-marino', 'সান মারিনো' ) ),
		array( 'bn' => 'সার্বিয়া', 'slug' => 'serbia', 'label' => 'দূতাবাস নেই — দায়িত্বে রোম', 'alias' => array( 'সার্বিয়া', 'সার্বিয়া', 'Serbia', 'serbia' ) ),
		array( 'bn' => 'সুইজারল্যান্ড', 'slug' => 'switzerland-geneva', 'label' => 'জেনেভায় বাংলাদেশ স্থায়ী মিশন', 'alias' => array( 'সুইজারল্যান্ড', 'Switzerland', 'switzerland' ) ),
		array( 'bn' => 'সুইডেন', 'slug' => 'sweden-stockholm', 'label' => 'স্টকহোমে বাংলাদেশ দূতাবাস', 'alias' => array( 'Sweden', 'sweden', 'সুইডেন' ) ),
		array( 'bn' => 'স্পেন', 'slug' => 'spain-madrid', 'label' => 'মাদ্রিদে বাংলাদেশ দূতাবাস', 'alias' => array( 'Spain', 'spain', 'স্পেন' ) ),
		array( 'bn' => 'স্লোভাকিয়া', 'slug' => 'slovakia', 'label' => 'দূতাবাস নেই — দায়িত্বে ভিয়েনা', 'alias' => array( 'স্লোভাকিয়া', 'স্লোভাকিয়া', 'Slovakia', 'slovakia' ) ),
		array( 'bn' => 'স্লোভেনিয়া', 'slug' => 'slovenia', 'label' => 'দূতাবাস নেই — দায়িত্বে ভিয়েনা', 'alias' => array( 'স্লোভেনিয়া', 'স্লোভেনিয়া', 'Slovenia', 'slovenia' ) ),
		array( 'bn' => 'হাঙ্গেরি', 'slug' => 'hungary', 'label' => 'দূতাবাস নেই — দায়িত্বে ভিয়েনা', 'alias' => array( 'হাঙ্গেরি', 'Hungary', 'hungary', 'হাংগেরি' ) ),
		array( 'bn' => 'আজারবাইজান', 'slug' => 'azerbaijan', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'Azerbaijan', 'azerbaijan', 'আজারবাইজান' ) ),
		array( 'bn' => 'আর্মেনিয়া', 'slug' => 'armenia', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'আর্মেনিয়া', 'Armenia', 'armenia' ) ),
		array( 'bn' => 'ইউক্রেন', 'slug' => 'ukraine', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'Ukraine', 'ukraine', 'ইউক্রেন' ) ),
		array( 'bn' => 'উজবেকিস্তান', 'slug' => 'uzbekistan-tashkent', 'label' => 'তাশখন্দে বাংলাদেশ দূতাবাস', 'alias' => array( 'উজবেকিস্তান', 'Uzbekistan', 'uzbekistan' ) ),
		array( 'bn' => 'কাজাখস্তান', 'slug' => 'kazakhstan', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'Kazakhstan', 'kazakhstan', 'কাজাখস্তান' ) ),
		array( 'bn' => 'কিরগিজস্তান', 'slug' => 'kyrgyzstan', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'কিরগিজস্তান', 'Kyrgyzstan', 'kyrgyzstan' ) ),
		array( 'bn' => 'জর্জিয়া', 'slug' => 'georgia', 'label' => 'দূতাবাস নেই — দায়িত্বে আঙ্কারা', 'alias' => array( 'জর্জিয়া', 'Georgia', 'georgia' ) ),
		array( 'bn' => 'তাজিকিস্তান', 'slug' => 'tajikistan', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'তাজিকিস্তান', 'Tajikistan', 'tajikistan' ) ),
		array( 'bn' => 'তুরস্ক', 'slug' => 'turkey-ankara', 'label' => 'আঙ্কারায় বাংলাদেশ দূতাবাস', 'alias' => array( 'ইস্তানবুল', 'istanbul', 'Türkiye', 'turkiye', 'türkiye', 'ankara', 'turkey', 'তুরস্ক' ) ),
		array( 'bn' => 'তুর্কমেনিস্তান', 'slug' => 'turkmenistan', 'label' => 'দূতাবাস নেই — দায়িত্বে আঙ্কারা', 'alias' => array( 'তুর্কমেনিস্তান', 'Turkmenistan', 'turkmenistan' ) ),
		array( 'bn' => 'পোল্যান্ড', 'slug' => 'poland-warsaw', 'label' => 'ওয়ারশে বাংলাদেশ দূতাবাস', 'alias' => array( 'পোল্যান্ড', 'পোলান্ড', 'Poland', 'poland' ) ),
		array( 'bn' => 'বেলারুশ', 'slug' => 'belarus', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'Belarus', 'belarus', 'বেলারুশ' ) ),
		array( 'bn' => 'মলদোভা', 'slug' => 'moldova', 'label' => 'দূতাবাস নেই — দায়িত্বে বুখারেস্ট', 'alias' => array( 'Moldova', 'moldova', 'মোলদোভা', 'মলদোভা' ) ),
		array( 'bn' => 'রাশিয়া', 'slug' => 'russia-moscow', 'label' => 'মস্কোতে বাংলাদেশ দূতাবাস', 'alias' => array( 'রাশিয়া', 'Russia', 'russia', 'রাশিয়া' ) ),
		array( 'bn' => 'রোমানিয়া', 'slug' => 'romania-bucharest', 'label' => 'বুখারেস্টে বাংলাদেশ দূতাবাস', 'alias' => array( 'রুমানিয়া', 'রোমানিয়া', 'রোমানিয়া', 'Romania', 'romania' ) ),
		array( 'bn' => 'অ্যাঙ্গোলা', 'slug' => 'angola', 'label' => 'দূতাবাস নেই — দায়িত্বে আবুজা', 'alias' => array( 'অ্যাঙ্গোলা', 'Angola', 'angola' ) ),
		array( 'bn' => 'আইভরি কোস্ট', 'slug' => 'ivory-coast', 'label' => 'দূতাবাস নেই — দায়িত্বে প্যারিস', 'alias' => array( 'ivory-coast', 'আইভরি', 'cote-divoire', 'cote-d-ivoire', 'ivory', 'Côte d\'Ivoire', 'côte d\'ivoire', 'c-te-divoire', 'আইভরি কোস্ট' ) ),
		array( 'bn' => 'আলজেরিয়া', 'slug' => 'algeria-algiers', 'label' => 'আলজিয়ার্সে বাংলাদেশ দূতাবাস', 'alias' => array( 'আলজেরিয়া', 'আলজেরিয়া', 'Algeria', 'algeria' ) ),
		array( 'bn' => 'ইথিওপিয়া', 'slug' => 'ethiopia-addis-ababa', 'label' => 'আদ্দিস আবাবায় বাংলাদেশ দূতাবাস', 'alias' => array( 'ইথিওপিয়া', 'Ethiopia', 'ethiopia' ) ),
		array( 'bn' => 'ইরিত্রিয়া', 'slug' => 'eritrea', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'ইরিত্রিয়া', 'Eritrea', 'eritrea' ) ),
		array( 'bn' => 'উগান্ডা', 'slug' => 'uganda', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'উগান্ডা', 'Uganda', 'uganda' ) ),
		array( 'bn' => 'এসওয়াতিনি', 'slug' => 'eswatini', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'এসওয়াতিনি', 'Eswatini', 'eswatini' ) ),
		array( 'bn' => 'কঙ্গো প্রজাতন্ত্র', 'slug' => 'republic-of-the-congo', 'label' => 'দূতাবাস নেই — দায়িত্বে আবুজা', 'alias' => array( 'Republic of the Congo', 'republic of the congo', 'republic-of-the-congo', 'কঙ্গো প্রজাতন্ত্র' ) ),
		array( 'bn' => 'কেনিয়া', 'slug' => 'kenya-nairobi', 'label' => 'নাইরোবিতে বাংলাদেশ হাইকমিশন', 'alias' => array( 'কেনিয়া', 'কেনিয়া', 'Kenya', 'kenya' ) ),
		array( 'bn' => 'কেপ ভার্দে', 'slug' => 'cape-verde', 'label' => 'দূতাবাস নেই — দায়িত্বে লিসবন', 'alias' => array( 'Cabo Verde', 'cabo verde', 'cabo-verde', 'কেপ ভার্দে' ) ),
		array( 'bn' => 'কোমোরোস', 'slug' => 'comoros', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'Comoros', 'comoros', 'কোমোরোস' ) ),
		array( 'bn' => 'ক্যামেরুন', 'slug' => 'cameroon', 'label' => 'দূতাবাস নেই — দায়িত্বে আলজিয়ার্স', 'alias' => array( 'ক্যামেরুন', 'Cameroon', 'cameroon' ) ),
		array( 'bn' => 'গাম্বিয়া', 'slug' => 'gambia', 'label' => 'দূতাবাস নেই — দায়িত্বে আবুজা', 'alias' => array( 'গাম্বিয়া', 'Gambia', 'gambia' ) ),
		array( 'bn' => 'গিনি', 'slug' => 'guinea', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'Guinea', 'guinea', 'গিনি' ) ),
		array( 'bn' => 'গিনি-বিসাউ', 'slug' => 'guinea-bissau', 'label' => 'দূতাবাস নেই — দায়িত্বে লিসবন', 'alias' => array( 'Guinea-Bissau', 'guinea-bissau', 'গিনি-বিসাউ' ) ),
		array( 'bn' => 'গ্যাবন', 'slug' => 'gabon', 'label' => 'দূতাবাস নেই — দায়িত্বে আলজিয়ার্স', 'alias' => array( 'গ্যাবন', 'Gabon', 'gabon' ) ),
		array( 'bn' => 'ঘানা', 'slug' => 'ghana', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'Ghana', 'ghana', 'ঘানা' ) ),
		array( 'bn' => 'চাদ', 'slug' => 'chad', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'Chad', 'chad', 'চাদ' ) ),
		array( 'bn' => 'জাম্বিয়া', 'slug' => 'zambia', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'জাম্বিয়া', 'Zambia', 'zambia' ) ),
		array( 'bn' => 'জিবুতি', 'slug' => 'djibouti', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'Djibouti', 'djibouti', 'জিবুতি' ) ),
		array( 'bn' => 'জিম্বাবুয়ে', 'slug' => 'zimbabwe', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'জিম্বাবুয়ে', 'Zimbabwe', 'zimbabwe' ) ),
		array( 'bn' => 'টোগো', 'slug' => 'togo', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'Togo', 'togo', 'টোগো' ) ),
		array( 'bn' => 'ডিআর কঙ্গো', 'slug' => 'dr-congo', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'ডিআর কঙ্গো', 'DR Congo', 'dr congo', 'dr-congo' ) ),
		array( 'bn' => 'তানজানিয়া', 'slug' => 'tanzania', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'তানজানিয়া', 'Tanzania', 'tanzania' ) ),
		array( 'bn' => 'তিউনিসিয়া', 'slug' => 'tunisia', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'তিউনিসিয়া', 'Tunisia', 'tunisia' ) ),
		array( 'bn' => 'দক্ষিণ আফ্রিকা', 'slug' => 'south-africa-pretoria', 'label' => 'প্রিটোরিয়ায় বাংলাদেশ হাইকমিশন', 'alias' => array( 'দক্ষিণ আফ্রিকা', 'South Africa', 'south africa', 'south-africa' ) ),
		array( 'bn' => 'দক্ষিণ সুদান', 'slug' => 'south-sudan', 'label' => 'দূতাবাস নেই — দায়িত্বে আদ্দিস আবাবা', 'alias' => array( 'দক্ষিণ সুদান', 'South Sudan', 'south sudan', 'south-sudan' ) ),
		array( 'bn' => 'নাইজার', 'slug' => 'niger', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'নাইজার', 'Niger', 'niger' ) ),
		array( 'bn' => 'নাইজেরিয়া', 'slug' => 'nigeria-abuja', 'label' => 'আবুজায় বাংলাদেশ হাইকমিশন', 'alias' => array( 'নাইজেরিয়া', 'নাইজেরিয়া', 'Nigeria', 'nigeria' ) ),
		array( 'bn' => 'নামিবিয়া', 'slug' => 'namibia', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'নামিবিয়া', 'Namibia', 'namibia' ) ),
		array( 'bn' => 'নিরক্ষীয় গিনি', 'slug' => 'equatorial-guinea', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'Equatorial Guinea', 'equatorial guinea', 'equatorial-guinea', 'নিরক্ষীয় গিনি' ) ),
		array( 'bn' => 'বতসোয়ানা', 'slug' => 'botswana', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'বতসোয়ানা', 'Botswana', 'botswana' ) ),
		array( 'bn' => 'বুরকিনা ফাসো', 'slug' => 'burkina-faso', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'Burkina Faso', 'burkina faso', 'burkina-faso', 'বুরকিনা ফাসো' ) ),
		array( 'bn' => 'বুরুন্ডি', 'slug' => 'burundi', 'label' => 'দূতাবাস নেই — দায়িত্বে আদ্দিস আবাবা', 'alias' => array( 'বুরুন্ডি', 'Burundi', 'burundi' ) ),
		array( 'bn' => 'বেনিন', 'slug' => 'benin', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'Benin', 'benin', 'বেনিন' ) ),
		array( 'bn' => 'মধ্য আফ্রিকান প্রজাতন্ত্র', 'slug' => 'central-african-republic', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'মধ্য আফ্রিকান প্রজাতন্ত্র', 'Central African Republic', 'central african republic', 'central-african-republic' ) ),
		array( 'bn' => 'মরক্কো', 'slug' => 'morocco-rabat', 'label' => 'রাবাতে বাংলাদেশ দূতাবাস', 'alias' => array( 'Morocco', 'morocco', 'মরক্কো' ) ),
		array( 'bn' => 'মরিশাস', 'slug' => 'mauritius-port-louis', 'label' => 'পোর্ট লুইসে বাংলাদেশ হাইকমিশন', 'alias' => array( 'Mauritius', 'mauritius', 'মরিশাস' ) ),
		array( 'bn' => 'মাদাগাস্কার', 'slug' => 'madagascar', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'মাদাগাস্কার', 'Madagascar', 'madagascar' ) ),
		array( 'bn' => 'মালাউই', 'slug' => 'malawi', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'Malawi', 'malawi', 'মালাউই' ) ),
		array( 'bn' => 'মালি', 'slug' => 'mali', 'label' => 'দূতাবাস নেই — দায়িত্বে আলজিয়ার্স', 'alias' => array( 'Mali', 'mali', 'মালি' ) ),
		array( 'bn' => 'মিশর', 'slug' => 'egypt-cairo', 'label' => 'কায়রোতে বাংলাদেশ দূতাবাস', 'alias' => array( 'Egypt', 'egypt', 'মিশর' ) ),
		array( 'bn' => 'মোজাম্বিক', 'slug' => 'mozambique', 'label' => 'দূতাবাস নেই — দায়িত্বে লিসবন', 'alias' => array( 'Mozambique', 'mozambique', 'মোজাম্বিক' ) ),
		array( 'bn' => 'মৌরিতানিয়া', 'slug' => 'mauritania', 'label' => 'দূতাবাস নেই — দায়িত্বে আলজিয়ার্স', 'alias' => array( 'মৌরিতানিয়া', 'Mauritania', 'mauritania' ) ),
		array( 'bn' => 'রুয়ান্ডা', 'slug' => 'rwanda', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'রুয়ান্ডা', 'Rwanda', 'rwanda' ) ),
		array( 'bn' => 'লাইবেরিয়া', 'slug' => 'liberia', 'label' => 'দূতাবাস নেই — দায়িত্বে আবুজা', 'alias' => array( 'লাইবেরিয়া', 'Liberia', 'liberia' ) ),
		array( 'bn' => 'লিবিয়া', 'slug' => 'libya-tripoli', 'label' => 'ত্রিপোলিতে বাংলাদেশ দূতাবাস', 'alias' => array( 'লিবিয়া', 'লিবিয়া', 'Libya', 'libya' ) ),
		array( 'bn' => 'লেসোথো', 'slug' => 'lesotho', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'Lesotho', 'lesotho', 'লেসোথো' ) ),
		array( 'bn' => 'সাও তোমে ও প্রিন্সিপে', 'slug' => 'sao-tome-and-principe', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'São Tomé and Príncipe', 's-o-tome-and-principe', 'são tomé and príncipe', 'সাও তোমে ও প্রিন্সিপে' ) ),
		array( 'bn' => 'সিয়েরা লিওন', 'slug' => 'sierra-leone-freetown', 'label' => 'ফ্রিটাউনে বাংলাদেশ হাইকমিশন', 'alias' => array( 'Sierra Leone', 'sierra leone', 'sierra-leone', 'সিয়েরা লিওন' ) ),
		array( 'bn' => 'সুদান', 'slug' => 'sudan', 'label' => 'দূতাবাস নেই — দায়িত্বে আদ্দিস আবাবা', 'alias' => array( 'Sudan', 'sudan', 'সুদান' ) ),
		array( 'bn' => 'সেনেগাল', 'slug' => 'senegal', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'Senegal', 'senegal', 'সেনেগাল' ) ),
		array( 'bn' => 'সেশেলস', 'slug' => 'seychelles', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'Seychelles', 'seychelles', 'সেশেলস' ) ),
		array( 'bn' => 'সোমালিয়া', 'slug' => 'somalia', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'সোমালিয়া', 'Somalia', 'somalia' ) ),
		array( 'bn' => 'অ্যান্টিগুয়া ও বারবুডা', 'slug' => 'antigua-and-barbuda', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'অ্যান্টিগুয়া ও বারবুডা', 'Antigua and Barbuda', 'antigua and barbuda', 'antigua-and-barbuda' ) ),
		array( 'bn' => 'আর্জেন্টিনা', 'slug' => 'argentina', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'আর্জেন্টিনা', 'Argentina', 'argentina' ) ),
		array( 'bn' => 'ইকুয়েডর', 'slug' => 'ecuador', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'ইকুয়েডর', 'Ecuador', 'ecuador' ) ),
		array( 'bn' => 'উরুগুয়ে', 'slug' => 'uruguay', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'উরুগুয়ে', 'Uruguay', 'uruguay' ) ),
		array( 'bn' => 'এল সালভাদর', 'slug' => 'el-salvador', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'El Salvador', 'el salvador', 'el-salvador', 'এল সালভাদর' ) ),
		array( 'bn' => 'কলম্বিয়া', 'slug' => 'colombia', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'কলম্বিয়া', 'Colombia', 'colombia' ) ),
		array( 'bn' => 'কানাডা', 'slug' => 'canada-ottawa', 'label' => 'অটোয়ায় বাংলাদেশ হাইকমিশন', 'alias' => array( 'toronto', 'Canada', 'canada', 'ottawa', 'কানাডা', 'টরন্টো' ) ),
		array( 'bn' => 'কিউবা', 'slug' => 'cuba', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'কিউবা', 'Cuba', 'cuba' ) ),
		array( 'bn' => 'কোস্টারিকা', 'slug' => 'costa-rica', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'Costa Rica', 'costa rica', 'costa-rica', 'কোস্টারিকা' ) ),
		array( 'bn' => 'গায়ানা', 'slug' => 'guyana', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'গায়ানা', 'Guyana', 'guyana' ) ),
		array( 'bn' => 'গুয়াতেমালা', 'slug' => 'guatemala', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'গুয়াতেমালা', 'Guatemala', 'guatemala' ) ),
		array( 'bn' => 'গ্রেনাডা', 'slug' => 'grenada', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'গ্রেনাডা', 'Grenada', 'grenada' ) ),
		array( 'bn' => 'চিলি', 'slug' => 'chile', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'Chile', 'chile', 'চিলি' ) ),
		array( 'bn' => 'জ্যামাইকা', 'slug' => 'jamaica', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'জ্যামাইকা', 'Jamaica', 'jamaica' ) ),
		array( 'bn' => 'ডোমিনিকা', 'slug' => 'dominica', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'Dominica', 'dominica', 'ডোমিনিকা' ) ),
		array( 'bn' => 'ডোমিনিকান প্রজাতন্ত্র', 'slug' => 'dominican-republic', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'ডোমিনিকান প্রজাতন্ত্র', 'Dominican Republic', 'dominican republic', 'dominican-republic' ) ),
		array( 'bn' => 'ত্রিনিদাদ ও টোবাগো', 'slug' => 'trinidad-and-tobago', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'Trinidad and Tobago', 'trinidad and tobago', 'trinidad-and-tobago', 'ত্রিনিদাদ ও টোবাগো' ) ),
		array( 'bn' => 'নিকারাগুয়া', 'slug' => 'nicaragua', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'নিকারাগুয়া', 'Nicaragua', 'nicaragua' ) ),
		array( 'bn' => 'পানামা', 'slug' => 'panama', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'Panama', 'panama', 'পানামা' ) ),
		array( 'bn' => 'পেরু', 'slug' => 'peru', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'Peru', 'peru', 'পেরু' ) ),
		array( 'bn' => 'প্যারাগুয়ে', 'slug' => 'paraguay', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'প্যারাগুয়ে', 'Paraguay', 'paraguay' ) ),
		array( 'bn' => 'বলিভিয়া', 'slug' => 'bolivia', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'বলিভিয়া', 'Bolivia', 'bolivia' ) ),
		array( 'bn' => 'বার্বাডোস', 'slug' => 'barbados', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'বার্বাডোস', 'Barbados', 'barbados' ) ),
		array( 'bn' => 'বাহামা', 'slug' => 'bahamas', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'Bahamas', 'bahamas', 'বাহামা' ) ),
		array( 'bn' => 'বেলিজ', 'slug' => 'belize', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'Belize', 'belize', 'বেলিজ' ) ),
		array( 'bn' => 'ব্রাজিল', 'slug' => 'brazil-brasilia', 'label' => 'ব্রাসিলিয়ায় বাংলাদেশ দূতাবাস', 'alias' => array( 'ব্রাজিল', 'Brazil', 'brazil' ) ),
		array( 'bn' => 'ভেনেজুয়েলা', 'slug' => 'venezuela', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'ভেনেজুয়েলা', 'Venezuela', 'venezuela' ) ),
		array( 'bn' => 'মেক্সিকো', 'slug' => 'mexico-mexico-city', 'label' => 'মেক্সিকো সিটিতে বাংলাদেশ দূতাবাস', 'alias' => array( 'মেক্সিকো', 'Mexico', 'mexico' ) ),
		array( 'bn' => 'যুক্তরাষ্ট্র', 'slug' => 'usa-washington-dc', 'label' => 'ওয়াশিংটন ডিসিতে বাংলাদেশ দূতাবাস', 'alias' => array( 'United States', 'united states', 'united-states', 'যুক্তরাষ্ট্র', 'washington', 'america', 'আমেরিকা', 'ইউএসএ', 'usa' ) ),
		array( 'bn' => 'সুরিনাম', 'slug' => 'suriname', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'Suriname', 'suriname', 'সুরিনাম' ) ),
		array( 'bn' => 'সেন্ট কিটস ও নেভিস', 'slug' => 'saint-kitts-and-nevis', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'Saint Kitts and Nevis', 'saint kitts and nevis', 'saint-kitts-and-nevis', 'সেন্ট কিটস ও নেভিস' ) ),
		array( 'bn' => 'সেন্ট ভিনসেন্ট ও গ্রেনাডাইনস', 'slug' => 'saint-vincent-and-the-grenadines', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'Saint Vincent and the Grenadines', 'saint vincent and the grenadines', 'saint-vincent-and-the-grenadines', 'সেন্ট ভিনসেন্ট ও গ্রেনাডাইনস' ) ),
		array( 'bn' => 'সেন্ট লুসিয়া', 'slug' => 'saint-lucia', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'সেন্ট লুসিয়া', 'Saint Lucia', 'saint lucia', 'saint-lucia' ) ),
		array( 'bn' => 'হন্ডুরাস', 'slug' => 'honduras', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'Honduras', 'honduras', 'হন্ডুরাস' ) ),
		array( 'bn' => 'হাইতি', 'slug' => 'haiti', 'label' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন', 'alias' => array( 'Haiti', 'haiti', 'হাইতি' ) ),
		),
		'cities' => array(
		'jeddah' => 'saudi-arabia-jeddah',
		'জেদ্দা' => 'saudi-arabia-jeddah',
		'riyadh' => 'saudi-arabia-riyadh',
		'রিয়াদ' => 'saudi-arabia-riyadh',
		'রিয়াদ' => 'saudi-arabia-riyadh',
		'dubai' => 'uae-dubai',
		'দুবাই' => 'uae-dubai',
		'abu-dhabi' => 'uae-abu-dhabi',
		'abudhabi' => 'uae-abu-dhabi',
		'আবুধাবি' => 'uae-abu-dhabi',
		'karachi' => 'pakistan-karachi',
		'করাচি' => 'pakistan-karachi',
		'islamabad' => 'pakistan-islamabad',
		'ইসলামাবাদ' => 'pakistan-islamabad',
		'kolkata' => 'india-kolkata',
		'calcutta' => 'india-kolkata',
		'কলকাতা' => 'india-kolkata',
		'mumbai' => 'india-mumbai',
		'মুম্বাই' => 'india-mumbai',
		'bombay' => 'india-mumbai',
		'chennai' => 'india-chennai',
		'চেন্নাই' => 'india-chennai',
		'agartala' => 'india-agartala',
		'আগরতলা' => 'india-agartala',
		'guwahati' => 'india-guwahati',
		'গুয়াহাটি' => 'india-guwahati',
		'new-delhi' => 'india-new-delhi',
		'delhi' => 'india-new-delhi',
		'দিল্লি' => 'india-new-delhi',
		'নয়াদিল্লি' => 'india-new-delhi',
		'hong-kong' => 'china-hong-kong',
		'hongkong' => 'china-hong-kong',
		'হংকং' => 'china-hong-kong',
		'kunming' => 'china-kunming',
		'beijing' => 'china-beijing',
		'বেইজিং' => 'china-beijing',
		'milan' => 'italy-milan',
		'মিলান' => 'italy-milan',
		'rome' => 'italy-rome',
		'রোম' => 'italy-rome',
		'istanbul' => 'turkey-istanbul',
		'ইস্তানবুল' => 'turkey-istanbul',
		'ankara' => 'turkey-ankara',
		'আঙ্কারা' => 'turkey-ankara',
		'sydney' => 'australia-sydney',
		'সিডনি' => 'australia-sydney',
		'canberra' => 'australia-canberra',
		'toronto' => 'canada-toronto',
		'টরন্টো' => 'canada-toronto',
		'ottawa' => 'canada-ottawa',
		'new-york' => 'usa-new-york',
		'নিউইয়র্ক' => 'usa-new-york',
		'নিউ ইয়র্ক' => 'usa-new-york',
		'los-angeles' => 'usa-los-angeles',
		'miami' => 'usa-miami',
		'মায়ামি' => 'usa-miami',
		'washington' => 'usa-washington-dc',
		'ওয়াশিংটন' => 'usa-washington-dc',
		'london' => 'uk-london',
		'লন্ডন' => 'uk-london',
		'birmingham' => 'uk-birmingham',
		'manchester' => 'uk-manchester',
		'yangon' => 'myanmar-yangon',
		'rangoon' => 'myanmar-yangon',
		'sittwe' => 'myanmar-sittwe',
		),
		'labels' => array(
		'afghanistan' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'albania' => 'দূতাবাস নেই — দায়িত্বে এথেন্স',
		'algeria-algiers' => 'আলজিয়ার্সে বাংলাদেশ দূতাবাস',
		'andorra' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'angola' => 'দূতাবাস নেই — দায়িত্বে আবুজা',
		'antigua-and-barbuda' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'argentina' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'armenia' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'australia-canberra' => 'ক্যানবেরায় বাংলাদেশ হাইকমিশন',
		'australia-sydney' => 'সিডনিতে বাংলাদেশ কনস্যুলেট জেনারেল',
		'austria-vienna' => 'ভিয়েনায় বাংলাদেশ দূতাবাস',
		'azerbaijan' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'bahamas' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'bahrain-manama' => 'মানামায় বাংলাদেশ দূতাবাস',
		'barbados' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'belarus' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'belgium-brussels' => 'ব্রাসেলসে বাংলাদেশ দূতাবাস',
		'belize' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'benin' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'bhutan-thimphu' => 'থিম্পুতে বাংলাদেশ দূতাবাস',
		'bolivia' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'bosnia-and-herzegovina' => 'দূতাবাস নেই — দায়িত্বে দ্য হেগ',
		'botswana' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'brazil-brasilia' => 'ব্রাসিলিয়ায় বাংলাদেশ দূতাবাস',
		'brunei-bandar-seri-begawan' => 'বন্দর সেরি বেগাওয়ানে বাংলাদেশ হাইকমিশন',
		'bulgaria' => 'দূতাবাস নেই — দায়িত্বে বুখারেস্ট',
		'burkina-faso' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'burundi' => 'দূতাবাস নেই — দায়িত্বে আদ্দিস আবাবা',
		'cambodia' => 'দূতাবাস নেই — দায়িত্বে ব্যাংকক',
		'cameroon' => 'দূতাবাস নেই — দায়িত্বে আলজিয়ার্স',
		'canada-ottawa' => 'অটোয়ায় বাংলাদেশ হাইকমিশন',
		'canada-toronto' => 'টরন্টোতে বাংলাদেশ কনস্যুলেট জেনারেল',
		'cape-verde' => 'দূতাবাস নেই — দায়িত্বে লিসবন',
		'central-african-republic' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'chad' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'chile' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'china-beijing' => 'বেইজিংয়ে বাংলাদেশ দূতাবাস',
		'china-hong-kong' => 'হংকংয়ে বাংলাদেশ কনস্যুলেট জেনারেল',
		'china-kunming' => 'কুনমিংয়ে বাংলাদেশ কনস্যুলেট জেনারেল',
		'colombia' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'comoros' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'costa-rica' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'croatia' => 'দূতাবাস নেই — দায়িত্বে দ্য হেগ',
		'cuba' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'cyprus' => 'দূতাবাস নেই — দায়িত্বে বৈরুত',
		'czech-republic' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'denmark-copenhagen' => 'কোপেনহেগেনে বাংলাদেশ দূতাবাস',
		'djibouti' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'dominica' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'dominican-republic' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'dr-congo' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'ecuador' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'egypt-cairo' => 'কায়রোতে বাংলাদেশ দূতাবাস',
		'el-salvador' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'equatorial-guinea' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'eritrea' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'estonia' => 'দূতাবাস নেই — দায়িত্বে কোপেনহেগেন',
		'eswatini' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'ethiopia-addis-ababa' => 'আদ্দিস আবাবায় বাংলাদেশ দূতাবাস',
		'fiji' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'finland' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'france-paris' => 'প্যারিসে বাংলাদেশ দূতাবাস',
		'gabon' => 'দূতাবাস নেই — দায়িত্বে আলজিয়ার্স',
		'gambia' => 'দূতাবাস নেই — দায়িত্বে আবুজা',
		'georgia' => 'দূতাবাস নেই — দায়িত্বে আঙ্কারা',
		'germany-berlin' => 'বার্লিনে বাংলাদেশ দূতাবাস',
		'ghana' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'greece-athens' => 'এথেন্সে বাংলাদেশ দূতাবাস',
		'grenada' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'guatemala' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'guinea' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'guinea-bissau' => 'দূতাবাস নেই — দায়িত্বে লিসবন',
		'guyana' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'haiti' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'honduras' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'hungary' => 'দূতাবাস নেই — দায়িত্বে ভিয়েনা',
		'iceland' => 'দূতাবাস নেই — দায়িত্বে কোপেনহেগেন',
		'india-agartala' => 'আগরতলায় বাংলাদেশ সহকারী হাইকমিশন',
		'india-chennai' => 'চেন্নাইয়ে বাংলাদেশ ডেপুটি হাইকমিশন',
		'india-guwahati' => 'গুয়াহাটিতে বাংলাদেশ সহকারী হাইকমিশন',
		'india-kolkata' => 'কলকাতায় বাংলাদেশ ডেপুটি হাইকমিশন',
		'india-mumbai' => 'মুম্বাইয়ে বাংলাদেশ ডেপুটি হাইকমিশন',
		'india-new-delhi' => 'নয়াদিল্লিতে বাংলাদেশ হাইকমিশন',
		'indonesia-jakarta' => 'জাকার্তায় বাংলাদেশ দূতাবাস',
		'iran-tehran' => 'তেহরানে বাংলাদেশ দূতাবাস',
		'iraq-baghdad' => 'বাগদাদে বাংলাদেশ দূতাবাস',
		'ireland-dublin' => 'ডাবলিনে বাংলাদেশ দূতাবাস',
		'israel' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'italy-milan' => 'মিলানে বাংলাদেশ কনস্যুলেট জেনারেল',
		'italy-rome' => 'রোমে বাংলাদেশ দূতাবাস',
		'ivory-coast' => 'দূতাবাস নেই — দায়িত্বে প্যারিস',
		'jamaica' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'japan-tokyo' => 'টোকিওতে বাংলাদেশ দূতাবাস',
		'jordan-amman' => 'আম্মানে বাংলাদেশ দূতাবাস',
		'kazakhstan' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'kenya-nairobi' => 'নাইরোবিতে বাংলাদেশ হাইকমিশন',
		'kiribati' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'kuwait-kuwait-city' => 'কুয়েতে বাংলাদেশ দূতাবাস',
		'kyrgyzstan' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'laos' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'latvia' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'lebanon-beirut' => 'বৈরুতে বাংলাদেশ দূতাবাস',
		'lesotho' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'liberia' => 'দূতাবাস নেই — দায়িত্বে আবুজা',
		'libya-tripoli' => 'ত্রিপোলিতে বাংলাদেশ দূতাবাস',
		'liechtenstein' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'lithuania' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'luxembourg' => 'দূতাবাস নেই — দায়িত্বে ব্রাসেলস',
		'madagascar' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'malawi' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'malaysia-kuala-lumpur' => 'কুয়ালালামপুরে বাংলাদেশ হাইকমিশন',
		'maldives-male' => 'মালেতে বাংলাদেশ হাইকমিশন',
		'mali' => 'দূতাবাস নেই — দায়িত্বে আলজিয়ার্স',
		'malta' => 'দূতাবাস নেই — দায়িত্বে এথেন্স',
		'marshall-islands' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'mauritania' => 'দূতাবাস নেই — দায়িত্বে আলজিয়ার্স',
		'mauritius-port-louis' => 'পোর্ট লুইসে বাংলাদেশ হাইকমিশন',
		'mexico-mexico-city' => 'মেক্সিকো সিটিতে বাংলাদেশ দূতাবাস',
		'micronesia' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'moldova' => 'দূতাবাস নেই — দায়িত্বে বুখারেস্ট',
		'monaco' => 'দূতাবাস নেই — দায়িত্বে প্যারিস',
		'mongolia' => 'দূতাবাস নেই — দায়িত্বে বেইজিং',
		'montenegro' => 'দূতাবাস নেই — দায়িত্বে রোম',
		'morocco-rabat' => 'রাবাতে বাংলাদেশ দূতাবাস',
		'mozambique' => 'দূতাবাস নেই — দায়িত্বে লিসবন',
		'myanmar-sittwe' => 'সিত্তেতে বাংলাদেশ কনস্যুলেট',
		'myanmar-yangon' => 'ইয়াঙ্গুনে বাংলাদেশ দূতাবাস',
		'namibia' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'nauru' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'nepal-kathmandu' => 'কাঠমান্ডুতে বাংলাদেশ দূতাবাস',
		'netherlands-the-hague' => 'দ্য হেগে বাংলাদেশ দূতাবাস',
		'new-zealand-wellington' => 'ওয়েলিংটনে বাংলাদেশ হাইকমিশন',
		'nicaragua' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'niger' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'nigeria-abuja' => 'আবুজায় বাংলাদেশ হাইকমিশন',
		'north-korea' => 'দূতাবাস নেই — দায়িত্বে বেইজিং',
		'north-macedonia' => 'দূতাবাস নেই — দায়িত্বে বুখারেস্ট',
		'norway' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'oman-muscat' => 'মাস্কাটে বাংলাদেশ দূতাবাস',
		'pakistan-islamabad' => 'ইসলামাবাদে বাংলাদেশ হাইকমিশন',
		'pakistan-karachi' => 'করাচিতে বাংলাদেশ ডেপুটি হাইকমিশন',
		'palau' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'palestine' => 'দূতাবাস নেই — দায়িত্বে আম্মান',
		'panama' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'papua-new-guinea' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'paraguay' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'peru' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'philippines-manila' => 'ম্যানিলায় বাংলাদেশ দূতাবাস',
		'poland-warsaw' => 'ওয়ারশে বাংলাদেশ দূতাবাস',
		'portugal-lisbon' => 'লিসবনে বাংলাদেশ দূতাবাস',
		'qatar-doha' => 'দোহায় বাংলাদেশ দূতাবাস',
		'republic-of-the-congo' => 'দূতাবাস নেই — দায়িত্বে আবুজা',
		'romania-bucharest' => 'বুখারেস্টে বাংলাদেশ দূতাবাস',
		'russia-moscow' => 'মস্কোতে বাংলাদেশ দূতাবাস',
		'rwanda' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'saint-kitts-and-nevis' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'saint-lucia' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'saint-vincent-and-the-grenadines' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'samoa' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'san-marino' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'sao-tome-and-principe' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'saudi-arabia-jeddah' => 'জেদ্দায় বাংলাদেশ কনস্যুলেট জেনারেল',
		'saudi-arabia-riyadh' => 'রিয়াদে বাংলাদেশ দূতাবাস',
		'senegal' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'serbia' => 'দূতাবাস নেই — দায়িত্বে রোম',
		'seychelles' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'sierra-leone-freetown' => 'ফ্রিটাউনে বাংলাদেশ হাইকমিশন',
		'singapore' => 'সিঙ্গাপুরে বাংলাদেশ হাইকমিশন',
		'slovakia' => 'দূতাবাস নেই — দায়িত্বে ভিয়েনা',
		'slovenia' => 'দূতাবাস নেই — দায়িত্বে ভিয়েনা',
		'solomon-islands' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'somalia' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'south-africa-pretoria' => 'প্রিটোরিয়ায় বাংলাদেশ হাইকমিশন',
		'south-korea-seoul' => 'সিউলে বাংলাদেশ দূতাবাস',
		'south-sudan' => 'দূতাবাস নেই — দায়িত্বে আদ্দিস আবাবা',
		'spain-madrid' => 'মাদ্রিদে বাংলাদেশ দূতাবাস',
		'sri-lanka-colombo' => 'কলম্বোতে বাংলাদেশ হাইকমিশন',
		'sudan' => 'দূতাবাস নেই — দায়িত্বে আদ্দিস আবাবা',
		'suriname' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'sweden-stockholm' => 'স্টকহোমে বাংলাদেশ দূতাবাস',
		'switzerland-geneva' => 'জেনেভায় বাংলাদেশ স্থায়ী মিশন',
		'syria' => 'দূতাবাস নেই — দায়িত্বে আম্মান',
		'tajikistan' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'tanzania' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'thailand-bangkok' => 'ব্যাংককে বাংলাদেশ দূতাবাস',
		'timor-leste' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'togo' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'tonga' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'trinidad-and-tobago' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'tunisia' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'turkey-ankara' => 'আঙ্কারায় বাংলাদেশ দূতাবাস',
		'turkey-istanbul' => 'ইস্তানবুলে বাংলাদেশ কনস্যুলেট জেনারেল',
		'turkmenistan' => 'দূতাবাস নেই — দায়িত্বে আঙ্কারা',
		'tuvalu' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'uae-abu-dhabi' => 'আবুধাবিতে বাংলাদেশ দূতাবাস',
		'uae-dubai' => 'দুবাইয়ে বাংলাদেশ কনস্যুলেট জেনারেল',
		'uganda' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'uk-birmingham' => 'বার্মিংহামে বাংলাদেশ সহকারী হাইকমিশন',
		'uk-london' => 'লন্ডনে বাংলাদেশ হাইকমিশন',
		'uk-manchester' => 'ম্যানচেস্টারে বাংলাদেশ সহকারী হাইকমিশন',
		'ukraine' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'uruguay' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'usa-los-angeles' => 'লস অ্যাঞ্জেলেসে বাংলাদেশ কনস্যুলেট জেনারেল',
		'usa-miami' => 'মায়ামিতে বাংলাদেশ কনস্যুলেট জেনারেল',
		'usa-new-york' => 'নিউইয়র্কে বাংলাদেশ কনস্যুলেট জেনারেল',
		'usa-washington-dc' => 'ওয়াশিংটন ডিসিতে বাংলাদেশ দূতাবাস',
		'uzbekistan-tashkent' => 'তাশখন্দে বাংলাদেশ দূতাবাস',
		'vanuatu' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'venezuela' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'vietnam-hanoi' => 'হ্যানয়ে বাংলাদেশ দূতাবাস',
		'yemen' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'zambia' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		'zimbabwe' => 'দূতাবাস নেই — নিকটতম মিশন দেখুন',
		),
	);
	return $data;
}

function pi_emb_norm( $s ) {
	$s = wp_strip_all_tags( (string) $s );
	$s = html_entity_decode( $s, ENT_QUOTES, 'UTF-8' );
	$s = preg_replace( '/\s+/u', ' ', $s );
	return trim( $s );
}

function pi_emb_ascii_tokens( $s ) {
	$s = strtolower( $s );
	$s = strtr( $s, array( 'ü' => 'u', 'ö' => 'o', 'ä' => 'a', 'é' => 'e', 'è' => 'e', 'ç' => 'c', 'í' => 'i', 'ó' => 'o', 'á' => 'a', 'ú' => 'u', 'ñ' => 'n', 'ø' => 'o' ) );
	$parts = preg_split( '/[^a-z0-9]+/', $s, -1, PREG_SPLIT_NO_EMPTY );
	return $parts ? $parts : array();
}

function pi_emb_match_post( $post = null ) {
	$post = get_post( $post );
	if ( ! $post || $post->post_type !== 'post' ) {
		return null;
	}
	$slug = $post->post_name;
	if ( preg_match( '/^(bmet-report-|ajker-takar-rate-)/', $slug ) ) {
		return null;
	}

	$title = pi_emb_norm( get_the_title( $post ) );
	$bits  = array( $title, $slug );
	foreach ( get_the_category( $post ) as $c ) {
		$bits[] = $c->name;
		$bits[] = $c->slug;
	}
	$tags = get_the_tags( $post );
	if ( $tags ) {
		foreach ( $tags as $t ) {
			$bits[] = $t->name;
			$bits[] = $t->slug;
		}
	}
	$hay   = pi_emb_norm( implode( ' ', $bits ) );
	$hay_l = function_exists( 'mb_strtolower' ) ? mb_strtolower( $hay, 'UTF-8' ) : strtolower( $hay );
	$tok   = array_flip( pi_emb_ascii_tokens( $slug . ' ' . $title . ' ' . implode( ' ', $bits ) ) );

	$cat = pi_emb_catalog();
	$city_hit = null;
	$city_len = 0;
	foreach ( $cat['cities'] as $alias => $slug_to ) {
		if ( pi_emb_alias_hit( $alias, $hay_l, $tok ) && ( function_exists( 'mb_strlen' ) ? mb_strlen( $alias, 'UTF-8' ) : strlen( $alias ) ) > $city_len ) {
			$city_hit = $slug_to;
			$city_len = mb_strlen( $alias, 'UTF-8' );
		}
	}

	$hits = array();
	foreach ( $cat['countries'] as $c ) {
		$best = 0;
		foreach ( $c['alias'] as $alias ) {
			if ( pi_emb_alias_hit( $alias, $hay_l, $tok ) ) {
				$len = function_exists( 'mb_strlen' ) ? mb_strlen( $alias, 'UTF-8' ) : strlen( $alias );
				if ( $len > $best ) {
					$best = $len;
				}
			}
		}
		if ( $best > 0 ) {
			$hits[] = array( 'score' => $best, 'c' => $c );
		}
	}

	if ( ! $hits && ! $city_hit ) {
		return null;
	}
	usort( $hits, function ( $a, $b ) { return $b['score'] - $a['score']; } );

	// City overrides the country primary when it belongs to a matched country, or when it is the only hit.
	if ( $city_hit ) {
		$use = $city_hit;
		$label = $cat['labels'][ $city_hit ] ?? 'বাংলাদেশ দূতাবাস';
		if ( count( $hits ) <= 1 || $hits[0]['score'] >= ( $hits[1]['score'] ?? 0 ) + 2 ) {
			return array( 'slug' => $use, 'label' => $label, 'multi' => false );
		}
	}

	if ( count( $hits ) >= 2 && $hits[0]['score'] < $hits[1]['score'] + 2 ) {
		return array( 'slug' => '', 'label' => 'বিদেশে বাংলাদেশ দূতাবাস তালিকা', 'multi' => true );
	}
	if ( ! $hits ) {
		return array( 'slug' => $city_hit, 'label' => $cat['labels'][ $city_hit ] ?? 'বাংলাদেশ দূতাবাস', 'multi' => false );
	}
	$c = $hits[0]['c'];
	$slug_to = $city_hit ? $city_hit : $c['slug'];
	$label = $cat['labels'][ $slug_to ] ?? $c['label'];
	return array( 'slug' => $slug_to, 'label' => $label, 'multi' => false );
}

function pi_emb_alias_hit( $alias, $hay_l, $tok ) {
	$alias = trim( $alias );
	if ( $alias === '' ) {
		return false;
	}
	$al = function_exists( 'mb_strtolower' ) ? mb_strtolower( $alias, 'UTF-8' ) : strtolower( $alias );
	if ( preg_match( '/[a-z]/', $al ) && ! preg_match( '/[\x{0980}-\x{09FF}]/u', $al ) ) {
		$slug = preg_replace( '/[^a-z0-9]+/', '-', strtolower( $al ) );
		$slug = trim( $slug, '-' );
		if ( strpos( $slug, '-' ) !== false ) {
			$hay_slug = preg_replace( '/[^a-z0-9]+/', '-', strtolower( $hay_l ) );
			return strpos( $hay_slug, $slug ) !== false;
		}
		return isset( $tok[ $slug ] );
	}
	// Bengali or mixed: substring, but require 3+ chars to avoid tiny fragments.
	$len = function_exists( 'mb_strlen' ) ? mb_strlen( $al, 'UTF-8' ) : strlen( $al );
	if ( $len < 3 ) {
		return false;
	}
	if ( function_exists( 'mb_strpos' ) ) {
		return mb_strpos( $hay_l, $al, 0, 'UTF-8' ) !== false;
	}
	return strpos( $hay_l, $al ) !== false;
}

function pi_emb_links_append_content( $content ) {
	if ( is_admin() || is_feed() || ! is_singular( 'post' ) || ! in_the_loop() ) {
		return $content;
	}
	if ( strpos( $content, 'class="pi-embassy-box"' ) !== false ) {
		return $content;
	}
	$match = pi_emb_match_post();
	if ( ! $match ) {
		return $content;
	}
	$hub = esc_url( pi_emb_url( '/embassy/' ) );
	if ( ! empty( $match['multi'] ) || $match['slug'] === '' ) {
		$line = 'বিদেশে বাংলাদেশ দূতাবাসের ঠিকানা ও ফোন: <a href="' . $hub . '">দূতাবাস তালিকা</a>।';
	} else {
		$url  = esc_url( pi_emb_url( '/embassy/' . $match['slug'] . '/' ) );
		$lab  = esc_html( $match['label'] );
		$line = 'এই দেশে বাংলাদেশ দূতাবাসের ঠিকানা ও ফোন: <a href="' . $url . '">' . $lab . '</a> · <a href="' . $hub . '">সব দেশের তালিকা</a>।';
	}
	$box = '<aside class="pi-embassy-box" data-pi-emb="post"><p>' . $line . '</p></aside>';
	return $content . $box;
}

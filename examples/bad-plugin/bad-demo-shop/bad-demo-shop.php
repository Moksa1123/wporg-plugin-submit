<?php
/**
 * Plugin Name:       Bad Demo Shop
 * Description:       Fixture for the wporg-plugin-submit self-test: every problem preflight must catch. DO NOT SHIP.
 * Version:           1.0.0
 * Requires at least: 6.5
 * Requires PHP:      7.4
 * Author:            moksa
 * License:           GPL-2.0-or-later
 * Text Domain:       bad-demo-shop
 *
 * @package BadDemoShop
 */

// PLANTED [4] version constant via define() disagrees with the header (preflight used to miss define()).
define( 'BADDEMO_VERSION', '1.0.1' );

// PLANTED [7] reserved wp_ prefix.
function wp_baddemo_helper() {
	return true;
}

// PLANTED [7] no prefix at all.
function save_settings() {
	// PLANTED [10] eval.
	eval( get_option( 'baddemo_snippet' ) );
}

// PLANTED [8] raw script tag instead of wp_enqueue_script().
function baddemo_footer() {
	echo '<script src="https://cdn.example.com/widget.js"></script>';
}
add_action( 'wp_footer', 'baddemo_footer' );

// PLANTED [9] handler reads $_POST with no nonce check.
function baddemo_ajax_save() {
	update_option( 'baddemo_note', sanitize_text_field( wp_unslash( $_POST['note'] ) ) );
}
add_action( 'wp_ajax_baddemo_save', 'baddemo_ajax_save' );

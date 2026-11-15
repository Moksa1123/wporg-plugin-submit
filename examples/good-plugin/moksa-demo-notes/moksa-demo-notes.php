<?php
/**
 * Plugin Name:       Moksa Demo Notes
 * Description:       Fixture for the wporg-plugin-submit self-test: a tiny plugin that passes preflight.
 * Version:           1.2.0
 * Requires at least: 6.5
 * Requires PHP:      7.4
 * Author:            moksa
 * License:           GPL-2.0-or-later
 * License URI:       https://www.gnu.org/licenses/gpl-2.0.html
 * Text Domain:       moksa-demo-notes
 *
 * @package MoksaDemoNotes
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

define( 'MOKSADN_VERSION', '1.2.0' );
define( 'MOKSADN_DIR', plugin_dir_path( __FILE__ ) );

require_once MOKSADN_DIR . 'includes/class-moksadn-admin.php';

/**
 * Enqueue the admin script on our own screen only.
 *
 * @param string $hook Current admin page hook.
 */
function moksadn_enqueue( $hook ) {
	if ( 'toplevel_page_moksadn' !== $hook ) {
		return;
	}
	wp_enqueue_script( 'moksadn-admin', plugins_url( 'assets/js/admin.js', __FILE__ ), array(), MOKSADN_VERSION, true );
	wp_add_inline_script( 'moksadn-admin', 'window.moksadnNonce = ' . wp_json_encode( wp_create_nonce( 'moksadn_save' ) ) . ';', 'before' );
}
add_action( 'admin_enqueue_scripts', 'moksadn_enqueue' );

/**
 * AJAX: save a note.
 */
function moksadn_ajax_save() {
	check_ajax_referer( 'moksadn_save', 'nonce' );
	if ( ! current_user_can( 'manage_options' ) ) {
		wp_send_json_error( null, 403 );
	}
	$note = isset( $_POST['note'] ) ? sanitize_text_field( wp_unslash( $_POST['note'] ) ) : '';
	update_option( 'moksadn_note', $note );
	wp_send_json_success();
}
add_action( 'wp_ajax_moksadn_save', 'moksadn_ajax_save' );

add_option( 'moksadn_settings', array() );

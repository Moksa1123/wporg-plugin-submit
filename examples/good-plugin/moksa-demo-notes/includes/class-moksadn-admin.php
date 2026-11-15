<?php
/**
 * Admin screen with a classic form post.
 *
 * @package MoksaDemoNotes
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

/**
 * Admin page.
 */
class Moksadn_Admin {

	/**
	 * Handle the settings form.
	 */
	public static function handle_post() {
		check_admin_referer( 'moksadn_settings' );
		if ( ! current_user_can( 'manage_options' ) ) {
			wp_die( esc_html__( 'Not allowed.', 'moksa-demo-notes' ) );
		}
		$title = isset( $_POST['title'] ) ? sanitize_text_field( wp_unslash( $_POST['title'] ) ) : '';
		update_option( 'moksadn_title', $title );
		wp_safe_redirect( admin_url( 'admin.php?page=moksadn' ) );
		exit;
	}
}
add_action( 'admin_post_moksadn_settings', array( 'Moksadn_Admin', 'handle_post' ) );

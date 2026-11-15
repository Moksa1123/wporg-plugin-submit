<?php
/**
 * Remove only this plugin's own options.
 *
 * @package MoksaDemoNotes
 */

if ( ! defined( 'WP_UNINSTALL_PLUGIN' ) ) {
	exit;
}

delete_option( 'moksadn_settings' );
delete_option( 'moksadn_note' );
delete_option( 'moksadn_title' );

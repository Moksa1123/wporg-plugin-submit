# Uninstall & lifecycle — clean up your data, keep the user's

> Every rule in this file is a row in `data/rules.csv` or `data/plugin-check-errors.csv` with its source and trust
> (官方原始碼 / 官方文件 / 站內風格 / 推論). Cite it with `python scripts/wporg.py search "<topic>"` before answering.

Reviewers note plugins that litter the database with orphaned options/tables on uninstall, and
plugins that **destroy user content** on deactivation. The rule: **deactivation stops activity;
uninstall removes the plugin's own data; neither deletes the user's content by default.**

## Three distinct lifecycle events

| Event | Fires when | Do | Don't |
|---|---|---|---|
| **Activation** (`register_activation_hook`) | plugin activated | create tables, set default options, schedule cron, flush rewrite *after* registering CPTs | heavy work, output, redirect-and-trap |
| **Deactivation** (`register_deactivation_hook`) | plugin deactivated | unschedule cron (`wp_clear_scheduled_hook`), flush rewrite | **delete options/tables/data** (user may reactivate) |
| **Uninstall** (`uninstall.php` or `register_uninstall_hook`) | plugin **deleted** | remove the plugin's own options/meta/transients/tables/cron/roles | delete user-generated content (orders, posts, media) by default |

## uninstall.php — the preferred form

A file named `uninstall.php` at the plugin root, run in isolation when the plugin is deleted.
**First line guards it** so it can't be hit directly:

```php
<?php
if ( ! defined( 'WP_UNINSTALL_PLUGIN' ) ) {
    exit;
}

// the plugin's own footprint only:
delete_option( 'moksafowo_settings' );
delete_option( 'moksafowo_version' );
delete_transient( 'moksafowo_api_cache' );
wp_clear_scheduled_hook( 'moksafowo_sync' );

global $wpdb;
$wpdb->query( "DROP TABLE IF EXISTS {$wpdb->prefix}mowc_log" );   // your prefixed table only
```

Prefer `uninstall.php` over `register_uninstall_hook()`. If you use the hook, its callback must
be a **plain function or static method** — never a closure or `$this` method (the plugin isn't
loaded at uninstall, so instances don't exist).

## Remove only YOUR footprint

Delete the prefixed things you created — options, transients, post/user/term meta, custom
tables, scheduled events, custom roles/caps (`remove_role`, `$role->remove_cap`). Use your
prefix to scope it; never `DELETE FROM {$wpdb->options}` broadly.

## Never delete user content silently

Orders, posts, products, uploaded media, customer records — the user's data — must **survive**
uninstall by default. If you offer cleanup, make it an **explicit opt-in setting**
("Delete all plugin data on uninstall", default **off**), and only then remove that data inside
the guard. Silent destruction of user content is a rejection and a support nightmare.

## Multisite

On a network, options/tables can exist per-site. If you support multisite, loop sites:

```php
if ( is_multisite() ) {
    foreach ( get_sites( array( 'fields' => 'ids' ) ) as $blog_id ) {
        switch_to_blog( $blog_id );
        delete_option( 'moksafowo_settings' );
        restore_current_blog();
    }
}
```

## Reply phrasing

> "Deactivation only unschedules cron and flushes rewrite rules — no data is removed, so
> reactivation is lossless. `uninstall.php` (guarded by `WP_UNINSTALL_PLUGIN`) removes only the
> plugin's own prefixed options, transients, table, and scheduled events. User content (orders,
> products) is never deleted; data removal is an explicit opt-in setting, off by default."

## Plugin Check / notes

No single code — this is a manual-review and good-practice item. Related:
`register_uninstall_hook` callback must be static/plain (fatal otherwise). See lifecycle in
`references/packaging.md` for what ships in the zip.

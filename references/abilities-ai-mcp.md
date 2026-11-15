# Abilities API · AI Client · MCP — submitting AI-enabled plugins

> Every rule in this file is a row in `data/rules.csv` or `data/plugin-check-errors.csv` with its source and trust
> (官方原始碼 / 官方文件 / 站內風格 / 推論). Cite it with `python scripts/wporg.py search "<topic>"` before answering.

The newest review surface. If your plugin registers **Abilities**, calls an **LLM**, or
exposes an **MCP** server, the reviewer applies every rule in this skill *plus* AI-specific
expectations: per-ability authorization, a hard data boundary, confirmation for destructive
actions, and **disclosure of the AI provider as an external service**. The three layers stack:

```
Abilities API  →  the substrate: register a capability with schema + permission + callback
AI Client      →  optional: a provider-agnostic PHP SDK to call an LLM from PHP
MCP adapter    →  optional transport: surfaces Abilities as tools/resources to AI agents
```

Requires the **Abilities API** (a canonical feature plugin, proposed for core; this stack
targets **WP 7.0**). Don't assume it exists — gate on it.

## 1. Registering an ability — the secure shape

```php
add_action( 'abilities_api_init', function () {
    wp_register_ability( 'mowc/get-order-status', array(   // vendor/name — prefix rule applies
        'label'             => __( 'Get order status', 'my-slug' ),
        'description'       => __( 'Return the status of one order the user may view.', 'my-slug' ),
        'input_schema'      => array(
            'type'       => 'object',
            'properties' => array( 'order_id' => array( 'type' => 'integer', 'minimum' => 1 ) ),
            'required'   => array( 'order_id' ),
        ),
        'output_schema'     => array(
            'type'       => 'object',
            'properties' => array( 'status' => array( 'type' => 'string' ) ),
        ),
        'permission_callback' => function ( $input ) {        // MANDATORY — not __return_true
            return current_user_can( 'edit_shop_order', (int) ( $input['order_id'] ?? 0 ) );
        },
        'execute_callback'  => array( $this, 'run_get_order_status' ),
        'meta'              => array( 'readonly' => true ),   // annotate side effects (see §4)
    ) );
} );
```

Non-negotiables the reviewer checks:

- **`permission_callback` on every ability** — object-level capability matching what the
  ability touches. `__return_true` is only acceptable for truly public, read-only, non-sensitive
  data (same rule as REST — see `references/capabilities.md`).
- **Ability name is namespaced** `vendor/name` and prefixed (`mowc/…`) — `references/prefixing.md`.
- **`input_schema` validates shape, not safety.** The framework validates types against the
  schema, but you still **sanitize inside `execute_callback`** before using a value in SQL,
  output, or a file path (`references/sanitization-escaping.md`). Schema ≠ sanitizer.
- **`output_schema`** declares exactly what leaves — keep it minimal; don't return whole
  objects with PII the caller didn't ask for.

## 2. The data boundary (the rule AI plugins fail)

An ability / MCP tool executes **as an authenticated WordPress user** and must return **only
data that user is authorized to see**. An AI agent asking "list all customer emails" must get
exactly what *that logged-in user's capabilities* allow — never more. Enforce with
`current_user_can()` inside the callback and capability-scoped queries (`wc_get_orders` with the
user's permissions), not by trusting the prompt. Leaking cross-user data through an ability is a
hard rejection and a real breach.

## 3. Treat model / agent input as hostile (prompt injection)

LLM output and agent-supplied arguments are **untrusted user input**. Never `eval`, never pass
to a shell, never use to build SQL unprepared, never let it escalate a capability check. Sanitize
and validate exactly as you would `$_POST`. A tool description an agent can influence must not be
able to talk your code into doing something the user's caps forbid.

## 4. Destructive actions need confirmation

Annotate side effects in `meta` (`'readonly' => true` for reads, `'destructive' => true` for
delete/refund/cancel/charge). For anything irreversible, **require an explicit human
confirmation step** — don't let an agent fire a refund or delete orders in one silent call.
Make destructive abilities opt-in and gate them behind a confirmation flag the UI sets, not the
model.

## 5. AI Client / external LLM = an external service → DISCLOSE it

If the plugin sends data to an LLM (OpenAI, Anthropic, Google, or via the WordPress PHP AI
Client SDK), that provider is a **third-party service**. wp.org requires disclosure in
readme.txt (`references/guidelines.md` §3/§4):

```
== External services ==
This plugin sends order/product text you submit to <AI provider> to generate replies, via
their API, only when you use the AI assistant. Data sent: <the prompt + selected order fields>.
<Provider> terms: <url> · Privacy: <url>
```

Also: the AI SDK must be **bundled** (Composer, GPL-compatible) — you may not pull executable
AI code from a remote server. API keys are stored encrypted/in options, **never** echoed to
logs or output. Default to no data leaving the site until the admin configures a provider.

## 6. MCP server endpoints — authenticate AND authorize every request

An MCP adapter exposes Abilities as **tools** (side effects) and **resources** (read-only data)
over an endpoint. For wp.org:

- **Authenticate** every request — Application Passwords or OAuth 2.1. Never ship an
  unauthenticated MCP endpoint that can read private data or mutate state.
- **Authorize per call** — the ability's `permission_callback` still runs; the transport does
  not bypass it. The authenticated user's caps are the ceiling.
- **Rate-limit / fail closed.** No nonce is possible (external agent), so the auth token is the
  gate — verify it before any ability runs; reject on missing/invalid.
- Read-only data → expose as a **resource**; anything with side effects → a **tool** with the
  destructive annotation and confirmation from §4.

## Quick checklist (AI plugins)

```
[ ] Every wp_register_ability has a real permission_callback (object-level cap), not __return_true
[ ] Ability names are vendor/name prefixed; input/output schema declared and minimal
[ ] execute_callback sanitizes input again (schema validates shape, not safety)
[ ] Data boundary: returns only what the current user's caps allow — no cross-user leakage
[ ] Model/agent input treated as untrusted (no eval/shell/unprepared SQL/cap escalation)
[ ] Destructive abilities annotated + gated behind explicit confirmation (no silent refunds/deletes)
[ ] LLM/AI SDK bundled (GPL-compatible); provider disclosed in == External services ==
[ ] API keys never logged/echoed; no data leaves the site until admin opts in
[ ] MCP endpoint authenticates (App Password/OAuth) AND runs each ability's permission_callback
```

## Reply phrasing

> "Each registered ability declares an explicit `permission_callback` enforcing an object-level
> capability; abilities return only data the authenticated user is authorized to access. Input
> is validated against the ability's JSON Schema and sanitized in the callback. Destructive
> abilities are annotated and require explicit confirmation. The AI provider is bundled and
> disclosed under *External services*; API keys are stored encrypted and never logged. The MCP
> endpoint requires authentication (Application Passwords) and runs each ability's permission
> check per request."

## Reference

WordPress Abilities API + AI Building Blocks: developers.wordpress.org / the WordPress AI Team
handbook. MCP: the Model Context Protocol spec (modelcontextprotocol.io) + the WordPress MCP
adapter feature plugin. Verify the current API surface before coding — this area moves fast.

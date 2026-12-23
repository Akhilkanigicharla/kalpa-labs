/* PinVeil for WordPress: front-end glue (GPL-2.0-or-later). Uses window.PinVeil from PinVeil's public script.
 * Asks this site for a session, mounts the pad, and asks this site for the result. No key, no PIN here. */
( function () {
	'use strict';
	var cfg = window.PinVeilWP;
	if ( ! cfg ) { return; }

	function post( path, body ) {
		return fetch( cfg.rest + path, {
			method: 'POST',
			credentials: 'same-origin',
			headers: { 'Content-Type': 'application/json', 'X-WP-Nonce': cfg.nonce },
			body: JSON.stringify( body )
		} ).then( function ( r ) {
			return r.json().then( function ( j ) {
				if ( ! r.ok ) { var e = new Error( ( j && j.message ) || cfg.text.error ); e.status = r.status; throw e; }
				return j;
			} );
		} );
	}

	function start( box ) {
		var status = box.nextElementSibling && box.nextElementSibling.classList.contains( 'pinveil-wp-status' ) ? box.nextElementSibling : null;
		var say = function ( t ) { if ( status ) { status.textContent = t; } };
		var ask = { user: box.getAttribute( 'data-user' ), mode: box.getAttribute( 'data-mode' ), sig: box.getAttribute( 'data-sig' ) };
		var refresh = function () { return post( 'session', ask ); };
		refresh().then( function ( s ) {
			if ( ! window.PinVeil ) { throw new Error( cfg.text.error ); }
			window.PinVeil.mount( box, {
				session: s.session, token: s.token, pairUrl: s.pairUrl, apiBase: cfg.apiBase, refresh: refresh,
				onDone: function ( d ) {
					say( cfg.text.checking );
					post( 'result', { session: d.session } ).then( function ( r ) {
						say( r.ok ? cfg.text.ok : r.result === 'locked' ? cfg.text.locked : cfg.text.no );
						box.dispatchEvent( new CustomEvent( 'pinveil-result', { bubbles: true, detail: { ok: r.ok } } ) );
						var to = box.getAttribute( 'data-redirect' );
						if ( r.ok && to ) { window.location.assign( to ); }
					} ).catch( function ( e ) { say( e.message ); } );
				}
			} );
		} ).catch( function ( e ) { say( e.message || cfg.text.error ); } );
	}

	function boot() { Array.prototype.forEach.call( document.querySelectorAll( '.pinveil-wp' ), start ); }
	if ( document.readyState === 'loading' ) { document.addEventListener( 'DOMContentLoaded', boot ); } else { boot(); }
}() );

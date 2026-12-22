/* PinVeil block editor UI (GPL-2.0-or-later). No build step: plain wp.* globals. */
( function ( wp ) {
	var el = wp.element.createElement, __ = wp.i18n.__;
	var InspectorControls = wp.blockEditor.InspectorControls, useBlockProps = wp.blockEditor.useBlockProps;
	var PanelBody = wp.components.PanelBody, SelectControl = wp.components.SelectControl, TextControl = wp.components.TextControl, Placeholder = wp.components.Placeholder;
	wp.blocks.registerBlockType( 'pinveil/pad', {
		edit: function ( props ) {
			var a = props.attributes, set = props.setAttributes;
			return el( 'div', useBlockProps(),
				el( InspectorControls, null,
					el( PanelBody, { title: __( 'PinVeil', 'pinveil' ) },
						el( SelectControl, { label: __( 'Mode', 'pinveil' ), value: a.mode, onChange: function ( v ) { set( { mode: v } ); }, options: [
							{ label: __( 'Shuffle', 'pinveil' ), value: 'shuffle' },
							{ label: __( 'Earphone Shift', 'pinveil' ), value: 'shift' },
							{ label: __( 'Phone Veil', 'pinveil' ), value: 'veil' }
						] } ),
						el( TextControl, { label: __( 'PinVeil user (current = the logged-in person)', 'pinveil' ), value: a.user, onChange: function ( v ) { set( { user: v } ); } } ),
						el( TextControl, { label: __( 'Go to this address after a match (optional)', 'pinveil' ), value: a.redirect, onChange: function ( v ) { set( { redirect: v } ); } } )
					)
				),
				el( Placeholder, { icon: 'lock', label: __( 'PinVeil PIN pad', 'pinveil' ), instructions: __( 'The pad appears on the published page.', 'pinveil' ) } )
			);
		},
		save: function () { return null; }
	} );
}( window.wp ) );

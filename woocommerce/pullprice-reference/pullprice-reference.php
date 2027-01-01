<?php
/**
 * Plugin Name: PullPrice Card Reference
 * Description: Show a separate market reference for a simple WooCommerce product.
 * Version: 0.1.0
 * Requires at least: 6.5
 * Requires PHP: 7.4
 * Requires Plugins: woocommerce
 * License: GPL-2.0-or-later
 */
defined( 'ABSPATH' ) || exit;

add_action( 'init', static function () {
    wp_register_script(
        'pullprice-reference-editor',
        plugins_url( 'editor.js', __FILE__ ),
        array( 'wp-blocks', 'wp-element', 'wp-block-editor' ),
        '0.1.0',
        true
    );
    register_block_type( __DIR__, array( 'render_callback' => 'pullprice_reference_render' ) );
} );

function pullprice_reference_render( $attributes, $content, $block ) {
    if ( ! function_exists( 'wc_get_product' ) || empty( $block->context['postId'] ) ) {
        return '';
    }
    $id = absint( $block->context['postId'] );
    if ( 'product' !== get_post_type( $id ) || 'publish' !== get_post_status( $id ) || post_password_required( $id ) ) {
        return '';
    }
    $product = wc_get_product( $id );
    if ( ! $product || ! $product->is_type( 'simple' ) ) {
        return '';
    }
    $url = $product->get_meta( 'pullprice_card_url', true );
    if ( ! is_string( $url ) || ! preg_match( '~\Ahttps://pull-price\.com/cards/[a-z0-9][a-z0-9-]{0,63}/[A-Za-z0-9_-]{1,64}/[A-Za-z0-9_-]{1,300}\z~', $url ) ) {
        return '';
    }
    $title = sprintf( 'PullPrice market reference for %s', wp_strip_all_tags( $product->get_name() ) );
    ob_start();
    ?>
    <aside <?php echo get_block_wrapper_attributes(); ?>>
        <details>
            <summary>Compare the market price</summary>
            <p>Check the printing and date. This reference is separate from the store price.</p>
            <iframe title="<?php echo esc_attr( $title ); ?>" src="<?php echo esc_url( $url . '/embed' ); ?>" width="280" height="182" style="display:block;width:360px;max-width:100%;border:0" loading="lazy" referrerpolicy="no-referrer"></iframe>
            <p>If the price is unavailable, use the listed store price or
                <a href="<?php echo esc_url( $url ); ?>" rel="noreferrer">check this printing on PullPrice</a>.
            </p>
        </details>
    </aside>
    <?php
    return ob_get_clean();
}

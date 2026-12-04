// EPIC shopping cart storage
const CART_KEY = "epicShoppingCart";

// Retrieve saved shopping cart
function getCart() {

    try {
        const cart = JSON.parse(localStorage.getItem(CART_KEY));

        return Array.isArray(cart) ? cart : [];

    } catch {
        return [];
    }
}

// Save shopping cart
function saveCart(cart) {

    localStorage.setItem(CART_KEY, JSON.stringify(cart));

    updateCartCount();
}

// Add a product to the shopping cart
function addToCart(productId, color, size, quantity) {

    const cart = getCart();

    // Check whether the same product and options already exist
    const existingItem = cart.find(item =>
        item.productId === productId &&
        item.color === color &&
        item.size === size
    );

    // Update quantity or add a new item
    if (existingItem) {

        existingItem.quantity = Math.min(
            existingItem.quantity + quantity, 10
        );

    } else {

        cart.push({
            productId: productId,
            color: color,
            size: size,
            quantity: quantity
        });

    }

    saveCart(cart);
}

// Calculate total number of items
function getCartCount() {

    return getCart().reduce(
        (total, item) => total + item.quantity, 0
    );
}

// Update shopping bag counters
function updateCartCount() {

    document.querySelectorAll(".cart-count").forEach(counter => {

        counter.textContent = getCartCount();

    });
}

// Update counters when the page loads
document.addEventListener("DOMContentLoaded", updateCartCount);
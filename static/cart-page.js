// Connect merchandise colors to translation keys
const cartColorKeys = {
    "Black": "colorBlack",
    "White": "colorWhite",
    "Cream": "colorCream",
    "Natural": "colorNatural",
    "Burgundy": "colorBurgundy"
};


// Display saved shopping bag products
function renderCart() {

    // Determine the current website language
    const language = document.documentElement.lang === "es"
        ? "es"
        : "en";

    const t = translations[language];

    // Translate browser tab title
    document.title = `${t.shoppingBagTitle} | ${t.shopTitle}`;

    const container = document.getElementById("cart-items");
    const cart = getCart();

    // Clear previous content
    container.innerHTML = "";

    let subtotal = 0;

    // Display translated empty shopping bag message
    if (cart.length === 0) {

        container.innerHTML = `
            <div class="empty-cart">

                <i data-lucide="shopping-bag"></i>

                <h2>${t.emptyCartTitle}</h2>

                <p>${t.emptyCartDescription}</p>

                <a href="/shop" class="btn-primary">
                    ${t.exploreShop}
                </a>

            </div>
        `;

    }

    // Display each saved product
    cart.forEach((item, index) => {

        const product = products.find(p =>
            p.id === item.productId
        );

        if (!product) return;

        // Calculate product total
        const itemTotal = product.price * item.quantity;

        subtotal += itemTotal;

        // Validate and translate the displayed product options
        const color = product.colors.includes(item.color)
            ? item.color
            : "";

        const size = product.sizes.includes(item.size)
            ? item.size
            : "";

        const translatedColor =
            t[cartColorKeys[color]] || color;

        // Combine color and size
        const productOptions = [
            translatedColor,
            size
        ].filter(Boolean).join(" · ");

        // Create shopping bag product card
        container.innerHTML += `
            <article class="cart-item">

                <div class="cart-item-image">

                    ${product.images.length > 0
                        ? `<img src="${product.images[0]}"
                                alt="${product.name}">`
                        : `<i data-lucide="shopping-bag"></i>`
                    }

                </div>

                <div class="cart-item-details">

                    <h3>${product.name}</h3>

                    <p>${productOptions}</p>

                    <p>
                        $${product.price.toFixed(2)}
                        ${t.priceEach}
                    </p>

                    <div class="cart-item-actions">

                        <div class="quantity-selector">

                            <button type="button"
                                onclick="changeQuantity(${index}, -1)"
                                aria-label="${t.decreaseQuantity}"
                                ${item.quantity <= 1 ? "disabled" : ""}>
                                −
                            </button>

                            <span>${Number(item.quantity)}</span>

                            <button type="button"
                                onclick="changeQuantity(${index}, 1)"
                                aria-label="${t.increaseQuantity}"
                                ${item.quantity >= 10 ? "disabled" : ""}>
                                +
                            </button>

                        </div>

                        <button type="button"
                                class="remove-item"
                                onclick="removeItem(${index})"
                                aria-label="${t.removeProduct}">

                            <i data-lucide="trash-2"></i>

                        </button>

                    </div>

                </div>

                <strong class="cart-item-price">
                    $${itemTotal.toFixed(2)}
                </strong>

            </article>
        `;

    });

    // Update order summary
    document.getElementById("cart-subtotal").textContent =
        `$${subtotal.toFixed(2)}`;

    document.getElementById("cart-total").textContent =
        `$${subtotal.toFixed(2)}`;

    updateCartCount();

    lucide.createIcons();
}


// Increase or decrease product quantity
function changeQuantity(index, amount) {

    const cart = getCart();

    if (!cart[index]) return;

    cart[index].quantity = Math.max(
        1,
        Math.min(10, Number(cart[index].quantity) + amount)
    );

    saveCart(cart);

    renderCart();
}


// Remove product from shopping bag
function removeItem(index) {

    const cart = getCart();

    cart.splice(index, 1);

    saveCart(cart);

    renderCart();
}


// Display shopping bag when page loads
renderCart();
// Keep track of the selected merchandise category
let selectedCategory = "All Products";

// Connect product categories to translation keys
const categoryTranslationKeys = {
    "All Products": "allProducts",
    "Apparel": "apparel",
    "Accessories": "accessories",
    "Collections": "collections"
};

// Display merchandise products
function renderProducts(category = selectedCategory) {

    // Remember the selected category
    selectedCategory = category;

    // Determine the current website language
    const language = document.documentElement.lang === "es"
        ? "es"
        : "en";

    const t = translations[language];

    const grid = document.getElementById("products-grid");

    // Filter products by selected category
    const filteredProducts = products.filter(product =>
        category === "All Products" ||
        product.category === category
    );

    // Clear previous products
    grid.innerHTML = "";

    // Display a translated message if the category is empty
    if (filteredProducts.length === 0) {

        grid.innerHTML = `
            <p class="empty-products">
                ${t.noProducts}
            </p>
        `;

        return;
    }

    // Generate each product card
    filteredProducts.forEach(product => {

        // Translate the product category
        const translatedCategory =
            t[categoryTranslationKeys[product.category]]
            || product.category;

        grid.innerHTML += `
            <article class="product-card">

                <div class="product-image">

                    ${product.images.length > 0
                        ? `<img src="${product.images[0]}"
                                alt="${product.name}">`
                        : `<i data-lucide="shopping-bag"></i>
                           <span>${t.comingSoon}</span>`
                    }

                </div>

                <div class="product-info">

                    <p class="product-category">
                        ${translatedCategory}
                    </p>

                    <h3>${product.name}</h3>

                    <p class="product-price">
                        $${product.price.toFixed(2)}
                    </p>

                    <a href="/shop/product/${product.id}"
                       class="product-button">
                        ${t.viewProduct}
                    </a>

                </div>

            </article>
        `;
    });

    // Refresh Lucide icons
    lucide.createIcons();
}

// Category filter functionality
document.querySelectorAll(".filter-btn").forEach(button => {

    button.addEventListener("click", () => {

        document.querySelectorAll(".filter-btn").forEach(btn =>
            btn.classList.remove("active")
        );

        button.classList.add("active");

        renderProducts(button.dataset.category);

    });

});

// Display all products when the page loads
renderProducts();
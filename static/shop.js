// Display merchandise products
function renderProducts(category = "All Products") {

    const grid = document.getElementById("products-grid");

    // Filter products by selected category
    const filteredProducts = products.filter(product =>
        category === "All Products" ||
        product.category === category
    );

    // Clear previous products
    grid.innerHTML = "";

    // Display a message if the category is empty
    if (filteredProducts.length === 0) {
        grid.innerHTML = `
            <p class="empty-products">
                No products in this category yet.
            </p>
        `;
        return;
    }

    // Generate each product card
    filteredProducts.forEach(product => {

        grid.innerHTML += `
            <article class="product-card">

                <div class="product-image">

                    ${product.images.length > 0
                        ? `<img src="${product.images[0]}"
                                alt="${product.name}">`
                        : `<i data-lucide="shopping-bag"></i>
                           <span>Coming Soon</span>`
                    }

                </div>

                <div class="product-info">

                    <p class="product-category">
                        ${product.category}
                    </p>

                    <h3>${product.name}</h3>

                    <p class="product-price">
                        $${product.price.toFixed(2)}
                    </p>

                    <button class="product-button" disabled>
                        View Product
                    </button>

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
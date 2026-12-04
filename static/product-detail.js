// Identify the selected product
const productPage = document.getElementById("product-detail");
const productId = productPage.dataset.productId;

const product = products.find(item => item.id === productId);

// Product category translation keys
const productCategoryKeys = {
    "Apparel": "apparel",
    "Accessories": "accessories",
    "Collections": "collections"
};

// Product color translation keys
const productColorKeys = {
    "Black": "colorBlack",
    "White": "colorWhite",
    "Cream": "colorCream",
    "Natural": "colorNatural",
    "Burgundy": "colorBurgundy"
};

// Retrieve the current language dictionary
function getProductTranslations() {

    const language = document.documentElement.lang === "es"
        ? "es"
        : "en";

    return translations[language];
}

// Update dynamic product translations
function updateProductLanguage() {

    const t = getProductTranslations();

    if (!product) {
        productPage.textContent = t.productNotFound;
        return;
    }

    document.title = `${product.name} | ${t.shopTitle}`;

    document.getElementById("detail-category").textContent =
        t[productCategoryKeys[product.category]]
        || product.category;

    document.getElementById("product-availability").textContent =
        product.available
        ? t.previewOnly
        : t.productUnavailable;

    // Translate color labels
    document.querySelectorAll(".color-label").forEach(label => {

        const color = label.dataset.color;

        label.textContent =
            t[productColorKeys[color]] || color;

    });
}


// Display product information
function renderProduct() {

    if (!product) {
        productPage.textContent = "Product not found.";
        return;
    }

    document.title = `${product.name} | EPIC Shop`;

    document.getElementById("detail-category").textContent =
        product.category;

    document.getElementById("detail-name").textContent =
        product.name;

    document.getElementById("detail-price").textContent =
        `$${product.price.toFixed(2)}`;

    document.getElementById("detail-description").textContent =
        product.description;

    document.getElementById("product-availability").textContent =
        product.available
        ? "Preview only — purchasing is not yet available."
        : "Currently unavailable";

    renderProductImages();
    renderOptions("color", product.colors);
    renderOptions("size", product.sizes);
    setupQuantity();

    lucide.createIcons();
}


// Display product images and thumbnails
function renderProductImages() {

    const mainImage = document.getElementById("main-product-image");
    const thumbnails = document.getElementById("product-thumbnails");

    // Display placeholder when no images are available
    if (product.images.length === 0) {

        mainImage.innerHTML = `
            <i data-lucide="shopping-bag"></i>
<span data-i18n="comingSoon">
    ${getProductTranslations().comingSoon}
</span>        `;

        return;
    }

    // Display main product image
    const image = document.createElement("img");

    image.src = product.images[0];
    image.alt = product.name;

    mainImage.replaceChildren(image);

    // Generate clickable thumbnails
    product.images.forEach(source => {

        const thumbnail = document.createElement("img");

        thumbnail.src = source;
        thumbnail.alt = product.name;

        thumbnail.addEventListener("click", () => {
            image.src = source;
        });

        thumbnails.appendChild(thumbnail);

    });
}


// Generate color and size options
function renderOptions(type, options) {

    const container = document.getElementById(`${type}-options`);
    const section = document.getElementById(`${type}-section`);

    // Hide options that do not apply to the product
    if (options.length === 0) {
        section.hidden = true;
        return;
    }

    options.forEach((option, index) => {

        const button = document.createElement("button");

        // Preserve the original product option
button.dataset.value = option;

// Display color swatches alongside color names
        // Display color swatches alongside color names
        if (type === "color") {

            const colorMap = {
                "Black": "#1C1C1C",
                "White": "#FFFFFF",
                "Cream": "#F5E8D0",
                "Natural": "#D8C8AA",
                "Burgundy": "#800020"
            };

            const swatch = document.createElement("span");

            swatch.className = "color-swatch";
            swatch.style.backgroundColor = colorMap[option] || "#CCCCCC";

 // Create a translatable color label
const label = document.createElement("span");

label.className = "color-label";
label.dataset.color = option;
label.textContent = option;

button.appendChild(swatch);
button.appendChild(label);
        } else {

            button.textContent = option;

        }

        button.className = "option-button";
        button.type = "button";
        // Select the first option automatically
        button.classList.toggle("active", index === 0);
        button.setAttribute("aria-pressed", index === 0);

        button.addEventListener("click", () => {

            container.querySelectorAll("button").forEach(btn => {

                btn.classList.remove("active");
                btn.setAttribute("aria-pressed", "false");

            });

            button.classList.add("active");
            button.setAttribute("aria-pressed", "true");

        });

        container.appendChild(button);

    });
}


// Product quantity selector
function setupQuantity() {

    let quantity = 1;

    const display = document.getElementById("product-quantity");
    const decrease = document.getElementById("decrease-quantity");
    const increase = document.getElementById("increase-quantity");

    function updateQuantity() {

        display.textContent = quantity;

        decrease.disabled = quantity <= 1;
        increase.disabled = quantity >= 10;

    }

    decrease.addEventListener("click", () => {

        if (quantity > 1) {
            quantity--;
        }

        updateQuantity();

    });

    increase.addEventListener("click", () => {

        if (quantity < 10) {
            quantity++;
        }

        updateQuantity();

    });

    updateQuantity();
}


// Add selected merchandise to shopping bag
// Add selected merchandise to shopping bag
function setupAddToBag() {

    const button = document.getElementById("add-to-bag");

    // Prevent unavailable products from being added
    if (!product || !product.available) {
        button.disabled = true;
        return;
    }

    button.disabled = false;

    button.addEventListener("click", () => {

        // Retrieve original color and size values
        const color = document.querySelector(
            "#color-options .active"
        )?.dataset.value || "";

        const size = document.querySelector(
            "#size-options .active"
        )?.dataset.value || "";

        // Retrieve selected quantity
        const quantity = Number(
            document.getElementById("product-quantity").textContent
        );

        // Save product to shopping bag
        try {

            addToCart(product.id, color, size, quantity);

        } catch (error) {

            console.error("Cart error:", error);

            alert(getProductTranslations().cartError);

            return;
        }

        // Display translated confirmation
        button.innerHTML = `
            <i data-lucide="check"></i>
            <span data-i18n="addedToBag">
                ${getProductTranslations().addedToBag}
            </span>
        `;

        button.disabled = true;

        lucide.createIcons();

        // Restore original button after two seconds
        setTimeout(() => {

            button.innerHTML = `
                <i data-lucide="shopping-bag"></i>
                <span data-i18n="addToBag">
                    ${getProductTranslations().addToBag}
                </span>
            `;

            button.disabled = false;

            lucide.createIcons();

        }, 2000);

    });
}

// Initialize product page
renderProduct();

updateProductLanguage();

if (product) {
    setupAddToBag();
}
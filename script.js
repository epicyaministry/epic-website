// Select the hamburger button
const menuToggle = document.querySelector(".menu-toggle");

// Select the navigation links
const navLinks = document.querySelector("#nav-links");

// Listen for a click on the hamburger button
menuToggle.addEventListener("click", function () {

    // Toggle the active class
    const isOpen = navLinks.classList.toggle("active");

    // Change the button icon
    menuToggle.textContent = isOpen ? "✕" : "☰";

    // Update accessibility information
    menuToggle.setAttribute("aria-expanded", isOpen);
});
// Initialize Lucide SVG icons
lucide.createIcons();
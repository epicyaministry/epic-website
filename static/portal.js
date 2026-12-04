// Retrieve the password field and visibility button
const passwordInput = document.getElementById("password");
const togglePassword = document.getElementById("toggle-password");

// Toggle password visibility
if (passwordInput && togglePassword) {

    togglePassword.addEventListener("click", function () {

        // Check whether the password is currently hidden
        const isHidden = passwordInput.type === "password";

        // Change the input type
        passwordInput.type = isHidden ? "text" : "password";

        // Update the visibility icon
        togglePassword.innerHTML = isHidden
            ? '<i data-lucide="eye-off"></i>'
            : '<i data-lucide="eye"></i>';

        // Update accessibility information
        togglePassword.setAttribute(
            "aria-label",
            isHidden ? "Hide password" : "Show password"
        );

        togglePassword.setAttribute(
            "aria-pressed",
            String(isHidden)
        );

        // Refresh Lucide icons
        if (typeof lucide !== "undefined") {
            lucide.createIcons();
        }

    });

}
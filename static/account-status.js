// Initialize the account status confirmation dialog
document.addEventListener("DOMContentLoaded", function () {

    // Retrieve the dialog elements
    const dialog = document.getElementById("account-status-dialog");
    const title = document.getElementById("status-dialog-title");
    const description = document.getElementById("status-dialog-description");
    const information = document.getElementById("status-dialog-information");
    const icon = document.getElementById("status-dialog-icon");
    const cancelButton = document.getElementById("cancel-status-change");
    const confirmButton = document.getElementById("confirm-status-change");

    // Retrieve account status forms
    const forms = document.querySelectorAll("form[data-status-action]");

    // Store the selected form
    let selectedForm = null;

        // Verify that all confirmation dialog elements exist
    if (
        !dialog ||
        !title ||
        !description ||
        !information ||
        !icon ||
        !cancelButton ||
        !confirmButton ||
        typeof dialog.showModal !== "function"
    ) {
        return;
    }

    // Intercept account status submissions
    forms.forEach(function (form) {

        form.addEventListener("submit", function (event) {

            event.preventDefault();

            selectedForm = form;

            const action = form.dataset.statusAction;
            const serverName = form.dataset.serverName;
            const isDeactivation = action === "deactivate";

            // Update the dialog appearance
            dialog.classList.toggle(
                "reactivation",
                !isDeactivation
            );

            // Update the heading
            title.textContent = isDeactivation
                ? "Deactivate Server Account?"
                : "Reactivate Server Account?";

            // Display the selected server's name
            description.textContent =
                `You are about to ${action} ${serverName}.`;

            // Update the confirmation button
            confirmButton.textContent = isDeactivation
                ? "Deactivate Account"
                : "Reactivate Account";

            // Update the dialog icon
            icon.innerHTML = isDeactivation
                ? '<i data-lucide="user-x"></i>'
                : '<i data-lucide="user-check"></i>';

            // Explain the consequences of the action
            information.innerHTML = isDeactivation
                ? `<ul>
                    <li>Portal access will be revoked.</li>
                    <li>Existing login sessions will be invalidated.</li>
                    <li>Outstanding password reset links will be invalidated.</li>
                    <li>Account information and committee assignments will be preserved.</li>
                   </ul>`
                : `<ul>
                    <li>Portal access will be restored.</li>
                    <li>Existing roles and committee permissions will be restored.</li>
                    <li>The server must sign in again.</li>
                   </ul>`;

            // Refresh Lucide icons
            if (window.lucide) {
                lucide.createIcons();
            }

            // Open the custom confirmation dialog
            dialog.showModal();

        });

    });

    // Cancel the selected action
    cancelButton.addEventListener("click", function () {
        dialog.close();
    });

    // Submit the form only after confirmation
    confirmButton.addEventListener("click", function () {

        if (selectedForm) {
            confirmButton.disabled = true;
            HTMLFormElement.prototype.submit.call(selectedForm);
        }

    });

    // Reset the selected form when the dialog closes
    dialog.addEventListener("close", function () {
        selectedForm = null;
        confirmButton.disabled = false;
    });

        // Enable account status buttons only after
    // the confirmation functionality is ready
    forms.forEach(function (form) {

        const button = form.querySelector('button[type="submit"]');

        if (button) {
            button.disabled = false;
        }

    });

});
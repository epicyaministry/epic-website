// Wait until the page has finished loading
document.addEventListener("DOMContentLoaded", function () {

    // Retrieve the search and filter controls
    const searchInput = document.getElementById("activity-search");
    const actionFilter = document.getElementById("activity-filter");
    const activityCards = document.querySelectorAll(".activity-card");
    const noResults = document.getElementById("activity-no-results");

    // Stop if the required controls are unavailable
    if (!searchInput || !actionFilter || !noResults) return;

    // Filter the administrative activity records
    function filterActivities() {

        const searchTerm = searchInput.value.trim().toLowerCase();
        const selectedAction = actionFilter.value;

        let visibleCount = 0;

        activityCards.forEach(function (card) {

            // Search all information inside the activity card
            const cardText = card.textContent.toLowerCase();

            // Retrieve the activity type
            const action = card.dataset.action;

            // Check whether the activity matches both filters
            const matchesSearch = cardText.includes(searchTerm);

            const matchesAction =
                selectedAction === "all" ||
                action === selectedAction;

            const isVisible = matchesSearch && matchesAction;

            // Show or hide the activity
            card.hidden = !isVisible;

            if (isVisible) {
                visibleCount++;
            }

        });

        // Display a message when no matching activities exist
        noResults.hidden =
            visibleCount > 0 || activityCards.length === 0;

    }

    // Update results whenever the administrator types
    searchInput.addEventListener("input", filterActivities);

    // Update results whenever the action filter changes
    actionFilter.addEventListener("change", filterActivities);

    // Apply the initial filter
    filterActivities();

});

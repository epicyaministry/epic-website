// Retrieve search and filter controls
const serverSearch = document.getElementById("server-search");
const roleFilter = document.getElementById("role-filter");
const statusFilter = document.getElementById("status-filter");
const serverRows = document.querySelectorAll(".server-row");
const serverResults = document.getElementById("server-results");

// Filter the server directory
function filterServers() {

    const search = serverSearch.value.toLowerCase().trim();
    const role = roleFilter.value;
    const status = statusFilter.value;

    let visibleCount = 0;

    serverRows.forEach(row => {

        // Check whether the account matches the search
        const matchesSearch = row.textContent
            .toLowerCase()
            .includes(search);

        // Check the selected role
        const matchesRole =
            role === "all" || row.dataset.role === role;

        // Check the selected status
        const matchesStatus =
            status === "all" || row.dataset.status === status;

        // Display only matching accounts
        const visible =
            matchesSearch && matchesRole && matchesStatus;

        row.hidden = !visible;

        if (visible) {
            visibleCount++;
        }

    });

    // Display the number of matching accounts
    serverResults.textContent =
        `Showing ${visibleCount} of ${serverRows.length} accounts`;

}

// Update results whenever a filter changes
serverSearch.addEventListener("input", filterServers);
roleFilter.addEventListener("change", filterServers);
statusFilter.addEventListener("change", filterServers);

// Initialize the results counter
filterServers();
// Responsive EPIC portal sidebar
document.addEventListener("DOMContentLoaded", function () {

    const workspace = document.querySelector(".portal-workspace");
    const sidebar = document.getElementById("portal-sidebar");
    const toggle = document.getElementById("sidebar-toggle");
    const overlay = document.getElementById("sidebar-overlay");

    // Stop if the sidebar elements are missing
    if (!workspace || !sidebar || !toggle || !overlay) return;

    // Detect mobile screen sizes
    const mobileScreen = window.matchMedia("(max-width: 768px)");

    // Detect smaller desktop windows
    const compactScreen = window.matchMedia("(max-width: 1200px)");

    // Retrieve the saved sidebar preference
    let preference = localStorage.getItem("epicSidebar");

    // Update button accessibility
    function updateToggle() {

        const expanded = mobileScreen.matches
            ? workspace.classList.contains("sidebar-open")
            : !workspace.classList.contains("sidebar-collapsed");

        toggle.setAttribute("aria-expanded", String(expanded));

        toggle.setAttribute(
            "aria-label",
            expanded ? "Collapse navigation" : "Expand navigation"
        );
    }

    // Adjust the sidebar to the screen size
    function updateSidebar() {

        workspace.classList.remove("sidebar-open");

        if (mobileScreen.matches) {

            workspace.classList.remove("sidebar-collapsed");
            sidebar.inert = true;

        } else {

            sidebar.inert = false;

            const collapsed = preference === null
                ? compactScreen.matches
                : preference === "collapsed";

            workspace.classList.toggle(
                "sidebar-collapsed",
                collapsed
            );
        }

        updateToggle();
    }

    // Close the mobile sidebar
    function closeSidebar() {

        workspace.classList.remove("sidebar-open");

        if (mobileScreen.matches) {
            sidebar.inert = true;
        }

        updateToggle();
        toggle.focus();
    }

    // Open or collapse the sidebar
    toggle.addEventListener("click", function () {

        if (mobileScreen.matches) {

            if (workspace.classList.contains("sidebar-open")) {
                closeSidebar();
            } else {
                workspace.classList.add("sidebar-open");
                sidebar.inert = false;
                sidebar.querySelector("a")?.focus();
            }

        } else {

            const collapsed = workspace.classList.toggle(
                "sidebar-collapsed"
            );

            preference = collapsed ? "collapsed" : "expanded";

            localStorage.setItem("epicSidebar", preference);
        }

        updateToggle();
    });

    // Close mobile navigation when clicking outside
    overlay.addEventListener("click", closeSidebar);

    // Close mobile navigation with the Escape key
    document.addEventListener("keydown", function (event) {

        if (event.key === "Escape" &&
            workspace.classList.contains("sidebar-open")) {

            closeSidebar();
        }
    });

    // Respond to browser resizing
    mobileScreen.addEventListener("change", updateSidebar);
    compactScreen.addEventListener("change", updateSidebar);

    // Initialize the sidebar
    updateSidebar();

});
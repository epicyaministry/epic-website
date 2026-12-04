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

// 3. Interactive events calendar

// Select calendar elements from HTML
const calendarMonth = document.querySelector("#calendar-month");
const calendarDays = document.querySelector("#calendar-days");
const prevMonth = document.querySelector("#prev-month");
const nextMonth = document.querySelector("#next-month");

// Get the current month and year
let currentDate = new Date();
// Display the month in the selected website language
function updateCalendarMonth() {

    const language = document.documentElement.lang;

    const locale = language === "es" ? "es-US" : "en-US";

    const monthName = currentDate.toLocaleDateString(locale, {
        month: "long",
        year: "numeric"
    });

    // Capitalize the first letter for visual consistency
    calendarMonth.textContent =
        monthName.charAt(0).toUpperCase() + monthName.slice(1);

}

// Find all scheduled events for a specific date
function getEventsForDate(date) {

    // Format the date to match events.js
    const year = date.getFullYear();
    const month = String(date.getMonth() + 1).padStart(2, "0");
    const day = String(date.getDate()).padStart(2, "0");

    const dateString = `${year}-${month}-${day}`;

    // Find recurring and special events
    return events.filter(function (event) {

        if (event.recurring) {

    // Exclude dates before the event begins
    if (event.startDate && dateString < event.startDate) {
        return false;
    }

    // Exclude dates after the event ends
    if (event.endDate && dateString > event.endDate) {
        return false;
    }

    // Exclude cancelled dates
    if (event.exceptions?.includes(dateString)) {
        return false;
    }

    // Daily recurring events
    if (event.frequency === "daily") {
        return true;
    }

    // Weekly recurring events
    return date.getDay() === event.weekday;
}

        return event.date === dateString;
    });
}

// Generate the calendar
function renderCalendar() {

    const year = currentDate.getFullYear();
    const month = currentDate.getMonth();

    // Display the month and year
// Display the translated month and year
updateCalendarMonth();

    // Find the first weekday of the month
    const firstDay = new Date(year, month, 1).getDay();

    // Find the total number of days in the month
    const totalDays = new Date(year, month + 1, 0).getDate();

    // Clear the previous calendar
    calendarDays.innerHTML = "";

    // Create empty spaces before the first day
    for (let i = 0; i < firstDay; i++) {
        calendarDays.appendChild(document.createElement("div"));
    }

    // Generate each calendar date
    for (let day = 1; day <= totalDays; day++) {

        const dayElement = document.createElement("div");

        dayElement.classList.add("calendar-day");
        dayElement.textContent = day;
        // Create a date for each calendar cell
        const cellDate = new Date(year, month, day);

        // Find events scheduled for this date
        const scheduledEvents = getEventsForDate(cellDate);

        // Highlight dates containing events
        if (scheduledEvents.length > 0) {
            dayElement.classList.add("event-day");
        }
        // Highlight today's date
        const today = new Date();

        if (
            year === today.getFullYear() &&
            month === today.getMonth() &&
            day === today.getDate()
        ) {
    dayElement.classList.add("today");
}
        // Listen for clicks on calendar dates
        dayElement.addEventListener("click", function () {

        // Remove the previous selection
        document.querySelectorAll(".calendar-day").forEach(function (cell) {
        cell.classList.remove("selected");
        });

        // Highlight the selected date
        dayElement.classList.add("selected");

        // Display event information
        showEvent(year, month, day);
    });
        calendarDays.appendChild(dayElement);
    }
}

// Navigate to the previous month
prevMonth.addEventListener("click", function () {
    currentDate.setDate(1);
    currentDate.setMonth(currentDate.getMonth() - 1);
    renderCalendar();
});

// Navigate to the next month
nextMonth.addEventListener("click", function () {
    currentDate.setDate(1);
    currentDate.setMonth(currentDate.getMonth() + 1);
    renderCalendar();
});

// Display the calendar when the website loads
renderCalendar();

// Display information for the selected date
function showEvent(year, month, day) {

    const eventInfo = document.querySelector("#calendar-event-info");
    const selectedDate = new Date(year, month, day);

// Get the currently selected website language
const language = document.documentElement.lang;
const locale = language === "es" ? "es-US" : "en-US";

// Format the selected date in the correct language
const formattedDate = selectedDate.toLocaleDateString(
    locale,
    {
        weekday: "long",
        month: "long",
        day: "numeric",
        year: "numeric"
    }
);

    // Retrieve events from events.js
    const scheduledEvents = getEventsForDate(selectedDate);

    // Display the selected date
    eventInfo.innerHTML = `<p>${formattedDate}</p>`;

    // Display a message if there are no events
    if (scheduledEvents.length === 0) {
        eventInfo.innerHTML += `
            <h4>${translations[language].noEvents}</h4>
<p>${translations[language].checkAnotherDate}</p>
        `;
        return;
    }

    // Display every event scheduled for this date
    scheduledEvents.forEach(function (event) {
        eventInfo.innerHTML += `
            <h4>${event.title}</h4>
            <p>${event.category}</p>
            <p>${event.time}</p>
            <p>${event.location}</p>
            <p>${event.description}</p>
        `;
    });
}

// 4. Automatically generate event cards

// 4. Automatically generate event cards

function renderEvents() {

    // Select the events container
    const eventsGrid = document.querySelector("#events-grid");

    // Clear existing event cards
    eventsGrid.innerHTML = "";

    // Generate a card for each event
    // Generate cards only for featured events
    events.filter(event => event.featured === true)
        .forEach(function (event) {

        // Determine how to display the event date
        // Determine how to display the event date
const eventDate = event.recurring
    ? event.frequency === "daily"
        ? `${event.startDate} — ${event.endDate}`
        : "Every " + ["Sunday", "Monday", "Tuesday",
            "Wednesday", "Thursday", "Friday",
            "Saturday"][event.weekday]
    : new Date(event.date + "T00:00:00")
        .toLocaleDateString("en-US", {
            month: "long",
            day: "numeric",
            year: "numeric"
        });

        // Create the event card
        eventsGrid.innerHTML += `
            <article class="event-card">

                <img src="${event.image}"
                     alt="${event.title}"
                     class="event-image">

                <div class="event-content">

                    <p class="event-category">${event.category}</p>

                    <h3>${event.title}</h3>

                    <div class="event-details">
                        <p>
                            <i data-lucide="calendar"></i>
                            ${eventDate}
                        </p>

                        <p>
                            <i data-lucide="clock"></i>
                            ${event.time}
                        </p>

                        <p>
                            <i data-lucide="map-pin"></i>
                            ${event.location}
                        </p>
                    </div>

                    <p class="event-description">
                        ${event.description}
                    </p>

                    <a href="${event.link}" class="event-button">
                        Learn More
                    </a>

                </div>
            </article>
        `;
    });

    // Generate icons for the new event cards
    lucide.createIcons();
}

// Display all events when the website loads
renderEvents();

// Generate a member's portrait and information
function createMember(member, role) {

    // Use a photograph if available, otherwise use a placeholder
    const portrait = member.image
        ? `<img src="${member.image}" alt="${member.name}">`
        : `<i data-lucide="user-round"></i>`;

    return `
        <div class="team-member">
            <div class="member-portrait">
                ${portrait}
            </div>
            <h4>${member.name}</h4>
            <p class="member-role">${role}</p>
        </div>
    `;
}

// Generate the leadership team
function renderLeadership() {

    const coordinator = document.getElementById("coordinator");
    const subcoordinators = document.getElementById("subcoordinators");

    coordinator.innerHTML = "";
    subcoordinators.innerHTML = "";

    leadership.forEach(function (member) {

        if (member.role === "Coordinator") {
            coordinator.innerHTML += createMember(member, member.role);
        } else {
            subcoordinators.innerHTML += createMember(member, member.role);
        }

    });
}

// Generate all EPIC committees
function renderCommittees() {

    const grid = document.getElementById("committees-grid");

    grid.innerHTML = "";

    committees.forEach(function (committee) {

        grid.innerHTML += `
            <article class="committee-card">

                <div class="committee-heading">
                    <i data-lucide="${committee.icon}"></i>
                    <h3>${committee.name}</h3>
                    <p>${committee.description}</p>
                </div>

                <div class="committee-director">
                    ${(committee.directors || []).map(director =>
                        createMember(director, "Director")
                    ).join("")}
                </div>

                <div class="committee-servers">
                    ${(committee.servers || []).map(server =>
                        createMember(server, "Server")
                    ).join("")}
                </div>

            </article>
        `;
    });
}

// Display leadership and committees
renderLeadership();
renderCommittees();

// Activate the newly generated Lucide icons
lucide.createIcons();
// Automatically update the copyright year
document.getElementById("copyright-year").textContent =
    new Date().getFullYear();
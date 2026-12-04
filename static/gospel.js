// Find the most recent Thursday in New Jersey
// Select the Thursday Gospel for the current week
// The new week begins Monday at midnight, New Jersey time

function getGospelDate() {

    const today = new Date(
        new Date().toLocaleDateString("en-US", {
            timeZone: "America/New_York"
        })
    );
// TEMPORARY TEST: Simulate next Monday
    // Calculate the beginning of the week (Monday)
    const daysSinceMonday = (today.getDay() + 6) % 7;

    today.setDate(today.getDate() - daysSinceMonday);

    // Move from Monday to Thursday
    today.setDate(today.getDate() + 3);

    return today;
}

// Generate the corresponding USCCB readings link
function getGospelLink(date) {

    const month = String(date.getMonth() + 1).padStart(2, "0");
    const day = String(date.getDate()).padStart(2, "0");
    const year = String(date.getFullYear()).slice(-2);

    return `https://bible.usccb.org/bible/readings/${month}${day}${year}.cfm`;
}
// Weekly Gospel content
const weeklyGospels = {

    "2026-12-03": {

        season: "First Week of Advent",

        reference: "Matthew 7:21, 24–27",

        verse: "Jesus calls us to build our lives on the solid foundation of His Word.",

        reflection: "Christ invites us not simply to listen to His Word, but to live it. During Advent, we are called to strengthen the foundations of our faith through prayer, trust and action.",

        question: "Am I building my life on Christ, or on things that will eventually pass away?"

    }

};
// Retrieve Scripture from the Douay-Rheims Catholic Bible
async function fetchScripture(reference) {

    if (!reference) return null;

    // Prepare the Scripture reference for the API
    const passage = encodeURIComponent(
        reference.replace(/[–—]/g, "-")
    );

    const apiURL =
        `https://bible-api.com/${passage}?translation=dra`;

    try {

        const response = await fetch(apiURL);

        if (!response.ok) {
            throw new Error("Scripture unavailable");
        }

        const data = await response.json();

        // Select the last verse of the Gospel passage
        const verses = data.verses;

        if (!verses?.length) return null;

        return verses[verses.length - 1].text.trim();

    } catch (error) {

        console.error("Scripture API error:", error);

        return null;
    }
}

// Retrieve Gospel information from the Catholic Readings API
async function fetchGospel(date) {

    const year = date.getFullYear();
    const month = String(date.getMonth() + 1).padStart(2, "0");
    const day = String(date.getDate()).padStart(2, "0");

    // Generate the API address for the selected date
    const apiURL = `https://cpbjr.github.io/catholic-readings-api/readings/${year}/${month}-${day}.json`;

    try {

        const response = await fetch(apiURL);

        if (!response.ok) {
            throw new Error("Gospel information unavailable");
        }

        return await response.json();

    } catch (error) {

        console.error("Gospel API error:", error);

        return null;
    }
}
// Display the current weekly Gospel
// Display the current weekly Gospel
async function renderWeeklyGospel() {

    const date = getGospelDate();

    const year = date.getFullYear();
    const month = String(date.getMonth() + 1).padStart(2, "0");
    const day = String(date.getDate()).padStart(2, "0");

    const dateKey = `${year}-${month}-${day}`;

    // Retrieve automatic Gospel information
    const apiData = await fetchGospel(date);

    // Retrieve EPIC's personalized reflection, if available
    const gospel = weeklyGospels[dateKey];

    // Retrieve an actual verse from this week's Gospel
const scripture = await fetchScripture(
    apiData?.readings?.gospel || gospel?.reference
);

    // Display the liturgical season
    document.getElementById("gospel-season").textContent =
        gospel?.season || apiData?.season || "Journey with Christ";

    // Display the Gospel reference
    document.getElementById("gospel-reference").textContent =
        apiData?.readings?.gospel ||
        gospel?.reference ||
        "This Week's Gospel";

// Display the actual Scripture quotation
document.getElementById("gospel-verse").textContent =
    scripture
        ? `“${scripture}”`
        : gospel?.verse ||
          "Take a moment to encounter Christ through Scripture.";

          // Identify the Bible translation when Scripture is available
document.getElementById("gospel-translation").textContent =
    scripture ? "Douay-Rheims Catholic Bible" : "";

    // Display reflections only when manually provided
document.getElementById("gospel-reflection").textContent =
    gospel?.reflection || "";

document.getElementById("gospel-reflection-section").hidden =
    !gospel?.reflection;

// Display meditation questions only when provided
document.getElementById("gospel-question").textContent =
    gospel?.question || "";

document.querySelector(".gospel-meditation").hidden =
    !gospel?.question;

    // Link to the official Gospel reading
    document.getElementById("gospel-link").href =
        apiData?.usccbLink || getGospelLink(date);
}

// Load the Gospel when the page opens
renderWeeklyGospel();
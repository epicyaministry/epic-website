// EPIC website translation dictionary
const translations = {

    // English translations
    en: {
        navHome: "Home",
        navAbout: "About Us",
        navEvents: "Events",
        navGallery: "Gallery",
        navMinistries: "Ministries",
        navContact: "Contact"
    },

    // Spanish translations
    es: {
        navHome: "Inicio",
        navAbout: "Sobre Nosotros",
        navEvents: "Eventos",
        navGallery: "Galería",
        navMinistries: "Ministerios",
        navContact: "Contacto"
    }

};
// Change the website language
function setLanguage(language) {

    // Update the document's language
    document.documentElement.lang = language;

    // Find and translate all elements with data-i18n
    document.querySelectorAll("[data-i18n]").forEach(element => {

        const key = element.dataset.i18n;

        if (translations[language][key]) {
            element.textContent = translations[language][key];
        }

    });

    // Highlight the selected language button
    document.querySelectorAll(".language-btn").forEach(button => {

        const isActive = button.dataset.lang === language;

        button.classList.toggle("active", isActive);
        button.setAttribute("aria-pressed", isActive);

    });

    // Remember the visitor's language preference
    localStorage.setItem("epicLanguage", language);

}
// Listen for language button clicks
document.querySelectorAll(".language-btn").forEach(button => {

    button.addEventListener("click", function() {

        setLanguage(button.dataset.lang);

    });

});

// Retrieve the visitor's saved language preference
const savedLanguage = localStorage.getItem("epicLanguage");

// Apply the saved language or default to English
setLanguage(savedLanguage === "es" ? "es" : "en");
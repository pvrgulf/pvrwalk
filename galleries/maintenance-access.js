(function () {
    const host = window.location.hostname.toLowerCase();
    const isLocalComputer = host === "localhost" || host === "127.0.0.1" || host === "::1";

    const linkSlot = document.getElementById("local-maintenance-link");
    if (linkSlot && isLocalComputer) {
        const link = document.createElement("a");
        link.href = "maintenance.html";
        link.className = "gallery-home";
        link.textContent = "GALLERY MAINTENANCE";
        linkSlot.append(link);
    }

    const maintenancePage = document.getElementById("maintenance-main");
    if (maintenancePage) {
        const message = document.getElementById("local-only-message");
        if (isLocalComputer) {
            maintenancePage.hidden = false;
            const app = document.createElement("script");
            app.src = "maintenance.js?v=3";
            document.body.append(app);
        } else if (message) {
            message.hidden = false;
        }
    }
})();

(function () {
    const host = window.location.hostname.toLowerCase();
    const isLocalComputer = host === "localhost" || host === "127.0.0.1" || host === "::1";
    const slot = document.getElementById("local-walk-maintenance-link");
    if (!slot || !isLocalComputer) return;

    const link = document.createElement("a");
    link.href = "poi-editor.html";
    link.className = "button";
    link.textContent = "WALK MAINTENANCE";
    slot.append(link);
})();

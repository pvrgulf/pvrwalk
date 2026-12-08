(function () {
    const host = window.location.hostname.toLowerCase();
    const isLocalComputer = host === "localhost" || host === "127.0.0.1" || host === "::1";
    const page = document.getElementById("poi-editor-main");

    if (isLocalComputer) {
        page.hidden = false;
        const app = document.createElement("script");
        app.src = "assets/js/poi-editor.js";
        document.body.append(app);
    } else {
        document.getElementById("local-only-message").hidden = false;
    }
})();

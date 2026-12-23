// Add this script to any page, then use an anchor with data-media-player="video".
(function () {
    if (window.CamboMediaPlayer) return;

    const scriptUrl = document.currentScript && document.currentScript.src;
    if (scriptUrl) {
        const stylesheet = document.createElement("link");
        stylesheet.rel = "stylesheet";
        stylesheet.href = new URL("../css/media-player.css?v=1", scriptUrl).href;
        document.head.append(stylesheet);
    }

    const dialog = document.createElement("dialog");
    dialog.className = "site-media-dialog";
    dialog.setAttribute("aria-labelledby", "site-media-title");
    dialog.innerHTML = `
        <div class="site-media-dialog__panel">
            <button class="site-media-dialog__close" type="button" aria-label="Close video">×</button>
            <h2 class="site-media-dialog__title" id="site-media-title"></h2>
            <video class="site-media-dialog__video" controls playsinline preload="metadata"></video>
            <p class="site-media-dialog__fallback">If playback does not start, <a>open or download the video</a>.</p>
        </div>
    `;
    document.body.append(dialog);

    const video = dialog.querySelector("video");
    const title = dialog.querySelector(".site-media-dialog__title");
    const closeButton = dialog.querySelector(".site-media-dialog__close");
    const fallbackLink = dialog.querySelector(".site-media-dialog__fallback a");
    let activeTrigger = null;

    function closePlayer() {
        if (dialog.open) dialog.close();
    }

    document.addEventListener("click", event => {
        const trigger = event.target.closest('[data-media-player="video"]');
        if (!trigger) return;
        if (event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;

        const source = trigger.dataset.videoSrc || trigger.href;
        if (!source) return;

        event.preventDefault();
        activeTrigger = trigger;
        title.textContent = trigger.dataset.mediaTitle || "Video";
        fallbackLink.href = source;
        video.src = source;
        dialog.showModal();
        video.play().catch(() => {});
    });

    closeButton.addEventListener("click", closePlayer);
    dialog.addEventListener("click", event => {
        if (event.target === dialog) closePlayer();
    });
    dialog.addEventListener("close", () => {
        video.pause();
        video.removeAttribute("src");
        video.load();
        if (activeTrigger && activeTrigger.isConnected) activeTrigger.focus();
        activeTrigger = null;
    });

    window.CamboMediaPlayer = {
        open(source, label) {
            title.textContent = label || "Video";
            fallbackLink.href = source;
            video.src = source;
            dialog.showModal();
            video.play().catch(() => {});
        }
    };
})();

// Add this script to any page, then use an anchor with data-media-player="video".
(function () {
    if (window.CamboMediaPlayer) return;

    const scriptUrl = document.currentScript && document.currentScript.src;
    if (scriptUrl) {
        const stylesheet = document.createElement("link");
        stylesheet.rel = "stylesheet";
        stylesheet.href = new URL("../css/media-player.css?v=3", scriptUrl).href;
        document.head.append(stylesheet);
    }

    const dialog = document.createElement("dialog");
    dialog.className = "site-media-dialog";
    dialog.setAttribute("aria-label", "Video player");
    dialog.innerHTML = `
        <div class="site-media-dialog__panel">
            <video class="site-media-dialog__video" playsinline preload="auto"></video>
            <button class="site-media-dialog__close" type="button">Close</button>
            <div class="site-media-dialog__loading" role="status">Loading video…</div>
            <div class="site-media-dialog__start" hidden>
                <button class="site-media-dialog__action" type="button">Start</button>
                <a class="site-media-dialog__fallback">Open or download video</a>
            </div>
            <div class="site-media-dialog__end" hidden>
                <button class="site-media-dialog__action site-media-dialog__repeat" type="button">Repeat</button>
                <button class="site-media-dialog__action site-media-dialog__end-close" type="button">Close</button>
            </div>
        </div>
    `;
    document.body.append(dialog);

    const video = dialog.querySelector("video");
    const closeButton = dialog.querySelector(".site-media-dialog__close");
    const loading = dialog.querySelector(".site-media-dialog__loading");
    const startPanel = dialog.querySelector(".site-media-dialog__start");
    const startButton = dialog.querySelector(".site-media-dialog__start .site-media-dialog__action");
    const fallbackLink = dialog.querySelector(".site-media-dialog__fallback");
    const endPanel = dialog.querySelector(".site-media-dialog__end");
    const repeatButton = dialog.querySelector(".site-media-dialog__repeat");
    const endCloseButton = dialog.querySelector(".site-media-dialog__end-close");
    let activeTrigger = null;

    function closePlayer() {
        if (dialog.open) dialog.close();
    }

    function playFromStart() {
        endPanel.hidden = true;
        startPanel.hidden = true;
        loading.hidden = true;
        if (video.readyState > 0) video.currentTime = 0;
        const playRequest = video.play();
        if (playRequest && typeof playRequest.catch === "function") {
            playRequest.catch(() => {
                if (!dialog.open) return;
                loading.hidden = true;
                startPanel.hidden = false;
                startButton.focus();
            });
        }
    }

    document.addEventListener("click", event => {
        const trigger = event.target.closest('[data-media-player="video"]');
        if (!trigger) return;
        if (event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;

        const source = trigger.dataset.videoSrc || trigger.href;
        if (!source) return;

        event.preventDefault();
        activeTrigger = trigger;
        video.setAttribute("aria-label", trigger.dataset.mediaTitle || "Video");
        fallbackLink.href = source;
        video.src = source;
        loading.hidden = false;
        startPanel.hidden = true;
        endPanel.hidden = true;
        dialog.showModal();
        const playRequest = video.play();
        if (playRequest && typeof playRequest.catch === "function") {
            playRequest.catch(() => {
                if (!dialog.open) return;
                loading.hidden = true;
                startPanel.hidden = false;
            });
        }
    });

    video.addEventListener("playing", () => {
        loading.hidden = true;
        startPanel.hidden = true;
        endPanel.hidden = true;
    });
    video.addEventListener("waiting", () => {
        if (!video.ended) loading.hidden = false;
    });
    video.addEventListener("ended", () => {
        loading.hidden = true;
        startPanel.hidden = true;
        endPanel.hidden = false;
        repeatButton.focus();
    });
    startButton.addEventListener("click", playFromStart);
    repeatButton.addEventListener("click", playFromStart);
    closeButton.addEventListener("click", closePlayer);
    endCloseButton.addEventListener("click", closePlayer);
    dialog.addEventListener("click", event => {
        if (event.target === dialog) closePlayer();
    });
    dialog.addEventListener("close", () => {
        video.pause();
        video.removeAttribute("src");
        video.removeAttribute("aria-label");
        video.load();
        loading.hidden = false;
        startPanel.hidden = true;
        endPanel.hidden = true;
        if (activeTrigger && activeTrigger.isConnected) activeTrigger.focus();
        activeTrigger = null;
    });

    window.CamboMediaPlayer = {
        open(source, label) {
            activeTrigger = null;
            video.setAttribute("aria-label", label || "Video");
            fallbackLink.href = source;
            video.src = source;
            loading.hidden = false;
            startPanel.hidden = true;
            endPanel.hidden = true;
            dialog.showModal();
            const playRequest = video.play();
            if (playRequest && typeof playRequest.catch === "function") {
                playRequest.catch(() => {
                    if (!dialog.open) return;
                    loading.hidden = true;
                    startPanel.hidden = false;
                });
            }
        }
    };
})();

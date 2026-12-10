(function () {
    const slot = document.querySelector(".poi-gallery-slot[data-poi-file]");
    if (!slot) return;

    const pageUrl = window.location.href;

    function galleryUrl(id) {
        return new URL("../../../galleries/" + encodeURIComponent(id) + "/", pageUrl);
    }

    function buildCard(poi, index) {
        const folderUrl = galleryUrl(poi.galleryId);
        const detailsUrl = new URL("gallery.json?time=" + Date.now(), folderUrl);
        return fetch(detailsUrl, { cache: "no-store" }).then(response => {
            if (!response.ok) throw new Error("Could not load “" + poi.galleryId + "”");
            return response.json();
        }).then(details => {
            const cover = details.cover || details.photos?.[0]?.file;
            if (!cover) throw new Error("No cover photo is available for “" + poi.galleryId + "”");
            const coverPhoto = (details.photos || []).find(photo => photo.file === cover);
            const card = document.createElement("article");
            card.className = "poi-card";
            card.id = "poi-" + (index + 1);
            card.tabIndex = 0;
            card.setAttribute("role", "group");
            card.setAttribute("aria-label", "Gallery: " + (details.title || poi.galleryId) + ". Press Enter to open.");

            const coverBox = document.createElement("div");
            coverBox.className = "poi-cover";
            const image = document.createElement("img");
            image.src = new URL("thumbnails/" + encodeURIComponent(cover), folderUrl).href;
            image.alt = coverPhoto?.alt || details.title || "Gallery cover";
            image.loading = "lazy";
            coverBox.append(image);

            const body = document.createElement("div");
            body.className = "poi-body";
            const title = document.createElement("h3");
            title.className = "gallery-title";
            title.textContent = details.title || poi.galleryId;
            const description = document.createElement("p");
            description.className = "gallery-description";
            description.textContent = details.description || "";
            description.hidden = !details.description;
            const link = document.createElement("a");
            link.className = "gallery-link";
            link.href = new URL("index.html", folderUrl).href;
            link.textContent = "View Gallery →";
            function openGallery() {
                const returnUrl = new URL(window.location.href);
                returnUrl.hash = card.id;
                const destination = new URL(link.href);
                destination.searchParams.set("returnTo", returnUrl.href);
                window.location.href = destination.href;
            }
            link.addEventListener("click", event => {
                event.preventDefault();
                openGallery();
            });
            card.addEventListener("click", event => {
                if (event.target.closest("a, button")) return;
                openGallery();
            });
            card.addEventListener("keydown", event => {
                if (event.target !== card || (event.key !== "Enter" && event.key !== " ")) return;
                event.preventDefault();
                openGallery();
            });
            body.append(title, description, link);
            card.append(coverBox, body);
            return card;
        });
    }

    const poiUrl = new URL(slot.dataset.poiFile, pageUrl);
    poiUrl.searchParams.set("time", Date.now());
    fetch(poiUrl, { cache: "no-store" }).then(response => {
        if (!response.ok) throw new Error("The POI list could not be loaded.");
        return response.json();
    }).then(data => {
        const records = data.pois || [];
        if (!records.length) {
            slot.remove();
            return;
        }
        return Promise.all(records.map(buildCard)).then(cards => {
            slot.replaceWith(...cards);
            if (window.location.hash) {
                let id = window.location.hash.slice(1);
                try { id = decodeURIComponent(id); } catch (_) { /* Keep the original hash. */ }
                const target = document.getElementById(id);
                if (target && id.startsWith("poi-")) {
                    window.requestAnimationFrame(() => target.scrollIntoView({ block: "center" }));
                }
            }
        });
    }).catch(error => {
        slot.textContent = error.message + " Please contact the site owner.";
    });
})();

(function () {
    const list = document.getElementById("poi-list");
    const walkSelect = document.getElementById("walk-select");
    const gallerySelect = document.getElementById("gallery-select");
    const categoryFilter = document.getElementById("category-filter");
    const preview = document.getElementById("gallery-preview");
    const status = document.getElementById("editor-status");
    const addButton = document.getElementById("add-gallery");
    const downloadButton = document.getElementById("download-poi");
    const currentHeading = document.getElementById("current-heading");
    const fileLocation = document.getElementById("file-location");
    const openWalkLink = document.getElementById("open-walk-link");
    let walks = [];
    let galleries = [];
    let byId = new Map();
    let selectedWalk = null;
    let poiData = { walkId: "", pois: [] };
    let hasPendingEdits = false;

    function galleryFolderUrl(id) {
        return new URL("../galleries/" + encodeURIComponent(id) + "/", window.location.href);
    }

    function walkFileUrl(walk, filename) {
        return new URL("walks/" + encodeURIComponent(walk.folder) + "/" + filename, window.location.href);
    }

    function pictureUrl(id, filename) {
        return new URL("thumbnails/" + encodeURIComponent(filename), galleryFolderUrl(id));
    }

    function coverFor(item) {
        return item.details?.cover || item.details?.photos?.[0]?.file || "";
    }

    function renderPreview() {
        preview.replaceChildren();
        const item = byId.get(gallerySelect.value);
        const alreadyAdded = item && poiData.pois.some(poi => poi.galleryId === item.id);
        addButton.disabled = !item || alreadyAdded || !selectedWalk;
        if (!item || !item.details || !coverFor(item)) return;

        const image = document.createElement("img");
        image.src = pictureUrl(item.id, coverFor(item));
        image.alt = "Cover picture for " + item.title;
        const text = document.createElement("div");
        const title = document.createElement("strong");
        title.textContent = item.title;
        const description = document.createElement("p");
        description.textContent = item.description || "This gallery does not have a description yet.";
        text.append(title, description);
        preview.append(image, text);
    }

    function renderGalleryChoices() {
        const selected = gallerySelect.value;
        const visible = galleries.filter(item => !categoryFilter.value || item.category === categoryFilter.value);
        gallerySelect.replaceChildren(new Option("Choose a gallery…", ""), ...visible.map(item => {
            const alreadyAdded = poiData.pois.some(poi => poi.galleryId === item.id);
            const label = item.title + " — " + (item.category || "No type") + (alreadyAdded ? " (already added)" : "");
            const option = new Option(label, item.id);
            option.disabled = alreadyAdded;
            return option;
        }));
        if (visible.some(item => item.id === selected)) gallerySelect.value = selected;
        renderPreview();
    }

    function renderPoiList() {
        list.replaceChildren();
        if (!poiData.pois.length) {
            const empty = document.createElement("li");
            empty.textContent = "No galleries have been added to this walk yet.";
            list.append(empty);
            return;
        }

        poiData.pois.forEach((poi, index) => {
            const item = byId.get(poi.galleryId);
            const li = document.createElement("li");
            const row = document.createElement("div");
            row.className = "poi-item";
            if (!item || !item.details) {
                const message = document.createElement("p");
                message.textContent = "Gallery details could not be loaded for “" + poi.galleryId + "”. Refresh the editor after running the gallery builder.";
                message.className = "error-message";
                row.append(message);
                li.append(row);
                list.append(li);
                return;
            }

            const image = document.createElement("img");
            image.src = pictureUrl(item.id, coverFor(item));
            image.alt = "Cover picture for " + item.title;
            const text = document.createElement("div");
            const title = document.createElement("h3");
            title.textContent = item.title;
            const description = document.createElement("p");
            description.textContent = item.description || "No gallery description has been added.";
            const category = document.createElement("small");
            category.textContent = item.category || "No type";
            text.append(title, description, category);

            const actions = document.createElement("div");
            actions.className = "poi-actions";
            const up = document.createElement("button");
            up.type = "button"; up.textContent = "Move up"; up.disabled = index === 0;
            up.setAttribute("aria-label", "Move " + item.title + " up");
            up.addEventListener("click", () => moveItem(index, -1));
            const down = document.createElement("button");
            down.type = "button"; down.textContent = "Move down"; down.disabled = index === poiData.pois.length - 1;
            down.setAttribute("aria-label", "Move " + item.title + " down");
            down.addEventListener("click", () => moveItem(index, 1));
            const remove = document.createElement("button");
            remove.type = "button"; remove.className = "remove-button"; remove.textContent = "Remove";
            remove.setAttribute("aria-label", "Remove " + item.title + " from this walk");
            remove.addEventListener("click", () => {
                poiData.pois.splice(index, 1);
                hasPendingEdits = true;
                renderPoiList();
                renderGalleryChoices();
                status.textContent = item.title + " removed. Download the POI list to keep this change.";
            });
            actions.append(up, down, remove);
            row.append(image, text, actions);
            li.append(row);
            list.append(li);
        });
    }

    function moveItem(index, direction) {
        const target = index + direction;
        if (target < 0 || target >= poiData.pois.length) return;
        [poiData.pois[index], poiData.pois[target]] = [poiData.pois[target], poiData.pois[index]];
        hasPendingEdits = true;
        renderPoiList();
        status.textContent = "The order has changed. Download the POI list to keep this change.";
    }

    function selectWalk(id) {
        const walk = walks.find(item => item.id === id);
        if (!walk) return;
        if (hasPendingEdits && !window.confirm("You have changes that have not been downloaded. Discard them and change walks?")) {
            walkSelect.value = selectedWalk.id;
            return;
        }

        selectedWalk = walk;
        hasPendingEdits = false;
        currentHeading.textContent = "Galleries currently on " + walk.id + " — " + walk.title;
        fileLocation.textContent = "webwalks/walks/" + walk.folder + "/poi.json";
        openWalkLink.href = walkFileUrl(walk, "index.html").href;
        walkSelect.value = walk.id;
        list.replaceChildren(Object.assign(document.createElement("li"), { textContent: "Loading this walk’s gallery list…" }));
        downloadButton.disabled = true;
        status.textContent = "Loading " + walk.title + "…";

        fetch(walkFileUrl(walk, "poi.json?time=" + Date.now()), { cache: "no-store" })
            .then(response => {
                if (response.status === 404) return { walkId: walk.id, pois: [] };
                if (!response.ok) throw new Error("Could not load the selected walk’s POI list.");
                return response.json();
            })
            .then(data => {
                poiData = { walkId: walk.id, pois: Array.isArray(data.pois) ? data.pois : [] };
                renderPoiList();
                renderGalleryChoices();
                downloadButton.disabled = false;
                status.textContent = "The list is ready. Add, remove, or reorder galleries, then download the updated file.";
            })
            .catch(error => {
                poiData = { walkId: walk.id, pois: [] };
                list.replaceChildren(Object.assign(document.createElement("li"), { textContent: error.message }));
                status.textContent = "This walk’s POI list could not be loaded.";
                status.className = "error-message";
            });
    }

    addButton.addEventListener("click", () => {
        const id = gallerySelect.value;
        const item = byId.get(id);
        if (!item || !selectedWalk || poiData.pois.some(poi => poi.galleryId === id)) return;
        poiData.pois.push({ galleryId: id });
        hasPendingEdits = true;
        renderPoiList();
        renderGalleryChoices();
        status.textContent = item.title + " added. Download the POI list to keep this change.";
    });

    gallerySelect.addEventListener("change", renderPreview);
    categoryFilter.addEventListener("change", renderGalleryChoices);
    walkSelect.addEventListener("change", () => selectWalk(walkSelect.value));

    downloadButton.addEventListener("click", () => {
        if (!selectedWalk) return;
        const blob = new Blob([JSON.stringify(poiData, null, 2) + "\n"], { type: "application/json" });
        const url = URL.createObjectURL(blob);
        const anchor = document.createElement("a");
        anchor.href = url;
        anchor.download = "poi.json";
        anchor.click();
        window.setTimeout(() => URL.revokeObjectURL(url), 1000);
        hasPendingEdits = false;
        status.textContent = "Downloaded poi.json. Replace the file in webwalks/walks/" + selectedWalk.folder + "/, then refresh that walk’s details page.";
    });

    Promise.all([
        fetch("walks-index.json?time=" + Date.now(), { cache: "no-store" }).then(response => {
            if (!response.ok) throw new Error("The list of walks could not be loaded.");
            return response.json();
        }),
        fetch("../galleries/maintenance-index.json?time=" + Date.now(), { cache: "no-store" }).then(response => {
            if (!response.ok) throw new Error("The list of galleries could not be loaded.");
            return response.json();
        })
    ]).then(([walkCatalog, galleryCatalog]) => {
        walks = walkCatalog.walks || [];
        walkSelect.replaceChildren(...walks.map(walk => new Option(walk.id + " — " + walk.title, walk.id)));
        walkSelect.disabled = false;

        const rows = galleryCatalog.galleries || [];
        return Promise.all(rows.map(row => fetch(new URL("gallery.json?time=" + Date.now(), galleryFolderUrl(row.id)), { cache: "no-store" })
            .then(response => response.ok ? response.json() : null)
            .then(details => ({
                id: row.id,
                title: details?.title || row.title || row.id,
                category: details?.category || row.category || "",
                description: details?.description || row.description || "",
                details
            }))));
    }).then(items => {
        galleries = items.sort((a, b) => a.title.localeCompare(b.title));
        byId = new Map(galleries.map(item => [item.id, item]));
        const categories = [...new Set(galleries.map(item => item.category).filter(Boolean))].sort();
        categoryFilter.replaceChildren(new Option("All types", ""), ...categories.map(category => new Option(category, category)));
        gallerySelect.disabled = false;
        renderGalleryChoices();
        const firstWalk = walks.find(walk => walk.id === "01A") || walks[0];
        if (!firstWalk) throw new Error("No walks are listed for maintenance.");
        selectWalk(firstWalk.id);
    }).catch(error => {
        list.replaceChildren(Object.assign(document.createElement("li"), { textContent: "The editor could not load its lists. Refresh the page, and run build-galleries.bat if new galleries were added." }));
        status.textContent = error.message;
        status.className = "error-message";
    });
})();

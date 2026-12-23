(function () {
    const list = document.getElementById("gallery-list");
    const editor = document.getElementById("gallery-editor");
    const filter = document.getElementById("category-filter");
    const status = document.getElementById("maintenance-status");
    const categoryOrderList = document.getElementById("category-order-list");
    const categoryOrderStatus = document.getElementById("category-order-status");
    const downloadCategoryOrder = document.getElementById("download-category-order");
    let downloadStatus = null;
    let galleries = [];
    let selectedId = "";
    let categoryOrder = [];
    let categoryOrderDirty = false;

    function renderCategoryOrder() {
        categoryOrderList.replaceChildren();
        categoryOrder.forEach((category, index) => {
            const item = document.createElement("li");
            const row = document.createElement("div"); row.className = "category-order-item";
            const name = document.createElement("strong"); name.textContent = category;
            const actions = document.createElement("div"); actions.className = "category-order-actions";
            const up = document.createElement("button");
            up.type = "button"; up.textContent = "↑ Move up"; up.disabled = index === 0;
            up.setAttribute("aria-label", "Move " + category + " up");
            up.addEventListener("click", () => moveCategory(index, -1));
            const down = document.createElement("button");
            down.type = "button"; down.textContent = "↓ Move down"; down.disabled = index === categoryOrder.length - 1;
            down.setAttribute("aria-label", "Move " + category + " down");
            down.addEventListener("click", () => moveCategory(index, 1));
            actions.append(up, down);
            row.append(name, actions); item.append(row); categoryOrderList.append(item);
        });
        downloadCategoryOrder.disabled = categoryOrder.length === 0;
    }

    function moveCategory(index, direction) {
        const target = index + direction;
        if (target < 0 || target >= categoryOrder.length) return;
        [categoryOrder[index], categoryOrder[target]] = [categoryOrder[target], categoryOrder[index]];
        categoryOrderDirty = true;
        renderCategoryOrder();
        categoryOrderStatus.textContent = "Order changed. Download the file, save it as galleries/category-order.json, then run build-galleries.bat.";
    }

    function loadCategoryOrder(categories) {
        fetch("category-order.json?time=" + Date.now(), { cache: "no-store" })
            .then(response => {
                if (response.status === 404) return { categories: [] };
                if (!response.ok) throw new Error("Could not load the saved category order.");
                return response.json();
            })
            .catch(() => {
                categoryOrderStatus.textContent = "Could not read the saved order. The categories are shown alphabetically; download a fresh order file to replace it.";
                return { categories: [] };
            })
            .then(saved => {
                const active = new Set(categories);
                const savedOrder = Array.isArray(saved.categories) ? saved.categories : [];
                categoryOrder = [...new Set(savedOrder.filter(category => typeof category === "string" && active.has(category)))];
                categoryOrder.push(...categories.filter(category => !categoryOrder.includes(category)));
                categoryOrderDirty = false;
                renderCategoryOrder();
            });
    }

    function makeField(parent, label, object, key, wide) {
        const wrapper = document.createElement("label");
        if (wide) wrapper.className = "wide";
        wrapper.append(document.createTextNode(label));
        const control = key === "description" || key === "alt" ? document.createElement("textarea") : document.createElement("input");
        control.value = object[key] || "";
        control.addEventListener("input", () => { object[key] = control.value; });
        wrapper.append(control); parent.append(wrapper);
    }

    function reorderPhoto(data, index, direction) {
        const target = index + direction;
        if (target < 0 || target >= data.photos.length) return;
        const movedPhotoFile = data.photos[index].file;
        [data.photos[index], data.photos[target]] = [data.photos[target], data.photos[index]];
        renderEditor(data);
        window.requestAnimationFrame(() => {
            const photoBlock = Array.from(editor.querySelectorAll(".maintenance-photo"))
                .find(block => block.dataset.photoFile === movedPhotoFile);
            if (photoBlock) {
                const buttons = Array.from(photoBlock.querySelectorAll(".photo-sequence-actions button"));
                const focusTarget = buttons.find(button => Number(button.dataset.moveDirection) === direction && !button.disabled)
                    || buttons.find(button => !button.disabled);
                if (focusTarget) focusTarget.focus();
            }
        });
        status.textContent = "Photo order changed. Download the gallery details, replace gallery.json, then run build-galleries.bat.";
    }

    function renderList() {
        list.replaceChildren();
        galleries.filter(item => !filter.value || item.category === filter.value).forEach(item => {
            const button = document.createElement("button"); button.type = "button"; button.className = "maintenance-item";
            button.setAttribute("aria-current", String(item.id === selectedId));
            button.classList.toggle("needs-details", Boolean(item.needsReview));
            button.textContent = item.title;
            const note = document.createElement("small");
            note.className = item.needsReview ? "needs-review" : "";
            const statusText = item.reviewStatus === "new" ? "NEW GALLERY · Needs details"
                : item.reviewStatus === "photos-changed" ? "PHOTOS CHANGED · Needs review"
                : item.needsReview ? "Needs details" : "";
            note.textContent = (statusText ? statusText + " · " : "") + item.category + " · " + item.photoCount + " photos";
            button.append(note);
            button.addEventListener("click", () => selectGallery(item.id));
            list.append(button);
        });
    }

    function renderEditor(data) {
        editor.replaceChildren();
        const form = document.createElement("div"); form.className = "maintenance-form";
        const heading = document.createElement("h2"); heading.textContent = data.title || selectedId; form.append(heading);
        const folderNote = document.createElement("p"); folderNote.className = "folder-note";
        folderNote.textContent = "Folder and page address: galleries/" + selectedId + "/";
        form.append(folderNote);
        const general = document.createElement("div"); general.className = "maintenance-fields";
        makeField(general, "Name shown to visitors", data, "title");
        makeField(general, "Category", data, "category");
        makeField(general, "Gallery description", data, "description", true);
        const coverLabel = document.createElement("label"); coverLabel.textContent = "Cover photo";
        const cover = document.createElement("select");
        (data.photos || []).forEach(photo => { const option = document.createElement("option"); option.value = photo.file; option.textContent = photo.title || photo.file; cover.append(option); });
        cover.value = data.cover;
        cover.addEventListener("change", () => { data.cover = cover.value; });
        coverLabel.append(cover); general.append(coverLabel); form.append(general);
        (data.photos || []).forEach((photo, index) => {
            const photoBlock = document.createElement("div"); photoBlock.className = "maintenance-photo";
            photoBlock.dataset.photoFile = photo.file;
            const divider = document.createElement("hr"); divider.className = "photo-divider"; photoBlock.append(divider);
            const sequenceRow = document.createElement("div"); sequenceRow.className = "photo-sequence-row";
            const title = document.createElement("h3"); title.textContent = "Photo " + (index + 1) + ": " + (photo.title || photo.file);
            const sequenceActions = document.createElement("div"); sequenceActions.className = "photo-sequence-actions";
            const moveUp = document.createElement("button");
            moveUp.type = "button"; moveUp.textContent = "↑ Move up"; moveUp.disabled = index === 0;
            moveUp.dataset.moveDirection = "-1";
            moveUp.setAttribute("aria-label", "Move photo " + (index + 1) + " up");
            moveUp.addEventListener("click", () => reorderPhoto(data, index, -1));
            const moveDown = document.createElement("button");
            moveDown.type = "button"; moveDown.textContent = "↓ Move down"; moveDown.disabled = index === data.photos.length - 1;
            moveDown.dataset.moveDirection = "1";
            moveDown.setAttribute("aria-label", "Move photo " + (index + 1) + " down");
            moveDown.addEventListener("click", () => reorderPhoto(data, index, 1));
            sequenceActions.append(moveUp, moveDown);
            sequenceRow.append(title); photoBlock.append(sequenceRow);
            const content = document.createElement("div"); content.className = "maintenance-photo-content";
            const image = document.createElement("img");
            image.className = "maintenance-photo-preview";
            image.src = encodeURIComponent(selectedId) + "/thumbnails/" + encodeURIComponent(photo.file);
            image.alt = photo.alt || photo.title || photo.file;
            image.loading = "lazy";
            image.onerror = () => { image.onerror = null; image.src = encodeURIComponent(selectedId) + "/" + encodeURIComponent(photo.file); };
            content.append(image);
            const fields = document.createElement("div"); fields.className = "maintenance-fields";
            makeField(fields, "Photo title", photo, "title");
            makeField(fields, "Photo description", photo, "description", true);
            makeField(fields, "Words to describe the photo for people using a screen reader", photo, "alt", true);
            content.append(fields, sequenceActions); photoBlock.append(content); form.append(photoBlock);
        });
        if ((data.photos || []).length) { const finalDivider = document.createElement("hr"); finalDivider.className = "photo-divider"; form.append(finalDivider); }
        const download = document.createElement("button"); download.type = "button"; download.className = "maintenance-download"; download.textContent = "Download this gallery’s details";
        download.addEventListener("click", () => {
            data._needsReview = false;
            delete data._maintenanceStatus;
            const blob = new Blob([JSON.stringify(data, null, 2) + "\n"], {type:"application/json"});
            const url = URL.createObjectURL(blob);
            const anchor = document.createElement("a"); anchor.href = url; anchor.download = "gallery.json"; anchor.click();
            window.setTimeout(() => URL.revokeObjectURL(url), 1000);
            downloadStatus.textContent = "Downloaded as gallery.json. Save it to galleries/" + selectedId + "/gallery.json, replacing the old file. Then run build-galleries.bat from File Explorer.";
            const row = galleries.find(item => item.id === selectedId); if (row) { row.needsReview = false; row.reviewStatus = ""; }
            renderList();
        });
        const downloadRow = document.createElement("div"); downloadRow.className = "maintenance-download-row";
        downloadStatus = document.createElement("span"); downloadStatus.id = "download-status"; downloadStatus.setAttribute("role", "status");
        downloadRow.append(download, downloadStatus); form.append(downloadRow); editor.append(form);
        status.textContent = "Editing galleries/" + selectedId + "/gallery.json";
    }

    function selectGallery(id) {
        selectedId = id; renderList();
        if (downloadStatus) downloadStatus.textContent = "";
        editor.replaceChildren(Object.assign(document.createElement("p"), {textContent:"Loading gallery details…"}));
        fetch(encodeURIComponent(id) + "/gallery.json").then(response => { if (!response.ok) throw new Error(); return response.json(); })
            .then(renderEditor)
            .catch(() => { editor.textContent = "Could not load this gallery’s details. Run build-galleries.bat first, then refresh this page."; });
    }

    function loadList() {
        status.textContent = "Loading galleries…";
        fetch("maintenance-index.json?time=" + Date.now()).then(response => { if (!response.ok) throw new Error(); return response.json(); })
            .then(data => {
                galleries = data.galleries || [];
                const categories = [...new Set(galleries.map(item => item.category).filter(Boolean))].sort();
                filter.replaceChildren(new Option("All categories", ""), ...categories.map(category => new Option(category, category)));
                loadCategoryOrder(categories);
                renderList();
                status.textContent = galleries.length ? "Choose a gallery to edit." : "No galleries found. Run build-galleries.bat to scan the folders.";
            })
            .catch(() => { status.textContent = "No current gallery list. Run build-galleries.bat to scan the folders, then refresh this page."; });
    }

    downloadCategoryOrder.addEventListener("click", () => {
        const data = { categories: categoryOrder };
        const blob = new Blob([JSON.stringify(data, null, 2) + "\n"], { type: "application/json" });
        const url = URL.createObjectURL(blob);
        const anchor = document.createElement("a");
        anchor.href = url; anchor.download = "category-order.json"; anchor.click();
        window.setTimeout(() => URL.revokeObjectURL(url), 1000);
        categoryOrderDirty = false;
        categoryOrderStatus.textContent = "Downloaded category-order.json. Save it as galleries/category-order.json, replacing the old file, then run build-galleries.bat.";
    });

    filter.addEventListener("change", renderList);
    document.getElementById("reload-list").addEventListener("click", () => {
        if (categoryOrderDirty && !window.confirm("You have changed the category order but have not downloaded it. Refresh the list anyway?")) return;
        loadList();
    });
    loadList();
})();

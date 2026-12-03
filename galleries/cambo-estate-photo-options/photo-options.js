(function () {
    const collectionsView = document.getElementById("collections-view");
    const collectionGrid = document.getElementById("collection-grid");
    const groupView = document.getElementById("group-view");
    const groupHeading = document.getElementById("group-heading");
    const groupDescription = document.getElementById("group-description");
    const groupPhotos = document.getElementById("group-photos");
    const status = document.getElementById("collection-status");
    const backButton = document.getElementById("back-to-collections");

    let collectionData = [];

    function makeImage(src, alt, className) {
        const image = document.createElement("img");
        image.src = src;
        image.alt = alt;
        image.loading = "lazy";
        if (className) image.className = className;
        return image;
    }

    function makeDescription(text, className) {
        const description = document.createElement("small");
        description.textContent = text;
        if (className) description.className = className;
        return description;
    }

    function renderCollections() {
        collectionGrid.replaceChildren();

        collectionData.forEach(function (collection) {
            const card = collection.type === "single"
                ? document.createElement("a")
                : document.createElement("button");
            card.className = collection.type === "single"
                ? "gallery-card zoom"
                : "gallery-card collection-card";

            let imageSrc;
            let imageAlt;
            let detail;

            if (collection.type === "single") {
                imageSrc = collection.photo.thumbnail || collection.photo.src;
                imageAlt = collection.photo.alt;
                card.href = collection.photo.src;
                card.dataset.caption = collection.photo.title + " — " + collection.photo.description;
                detail = collection.photo.description;
            } else {
                const coverPhoto = collection.photos.find(function (photo) {
                    return photo.id === collection.cover;
                });
                if (!coverPhoto) return;
                imageSrc = coverPhoto.thumbnail || coverPhoto.src;
                imageAlt = coverPhoto.alt;
                card.type = "button";
                card.dataset.collectionId = collection.id;
                card.setAttribute("aria-label", "Open " + collection.title + ", " + collection.photos.length + " photos");
                detail = collection.description + " " + collection.photos.length + " photos.";
                card.addEventListener("click", function () {
                    openGroup(collection.id);
                });
            }

            card.appendChild(makeImage(imageSrc, imageAlt, "collection-cover"));

            const title = document.createElement("span");
            title.textContent = collection.title;
            card.appendChild(title);
            card.appendChild(makeDescription(detail, "collection-type"));
            collectionGrid.appendChild(card);
        });
    }

    function openGroup(collectionId) {
        const collection = collectionData.find(function (item) {
            return item.id === collectionId && item.type === "group";
        });
        if (!collection) return;

        groupHeading.textContent = collection.title;
        groupDescription.textContent = collection.description;
        groupPhotos.replaceChildren();

        collection.photos.forEach(function (photo) {
            const link = document.createElement("a");
            link.className = "gallery-photo zoom";
            link.href = photo.src;
            link.dataset.gallery = collection.id;
            link.dataset.caption = photo.title + " — " + photo.description;
            link.appendChild(makeImage(photo.thumbnail || photo.src, photo.alt, ""));

            const title = document.createElement("span");
            title.className = "photo-caption";
            title.textContent = photo.title;
            link.appendChild(title);
            link.appendChild(makeDescription(photo.description, "photo-description"));
            groupPhotos.appendChild(link);
        });

        collectionsView.hidden = true;
        groupView.hidden = false;
        groupHeading.focus();
        window.scrollTo(0, 0);
    }

    backButton.addEventListener("click", function () {
        groupView.hidden = true;
        collectionsView.hidden = false;
        document.getElementById("collections-heading").focus();
        window.scrollTo(0, 0);
    });

    fetch("photos.json")
        .then(function (response) {
            if (!response.ok) throw new Error("Could not load photos.json");
            return response.json();
        })
        .then(function (data) {
            if (!Array.isArray(data.collections)) throw new Error("Photo collections are missing");
            collectionData = data.collections;
            renderCollections();
            status.textContent = "";
        })
        .catch(function (error) {
            console.error(error);
            status.textContent = "The photo data could not be loaded. Open this experiment from the website or a local web server.";
        });
})();

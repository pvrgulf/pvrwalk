(function () {
    const collection = document.getElementById("photo-options");
    const status = document.getElementById("photo-status");
    const buttons = Array.from(document.querySelectorAll("[data-layout-choice]"));

    buttons.forEach(function (button) {
        button.addEventListener("click", function () {
            const layout = button.dataset.layoutChoice;
            collection.dataset.layout = layout;
            buttons.forEach(function (item) {
                const active = item === button;
                item.classList.toggle("is-active", active);
                item.setAttribute("aria-pressed", String(active));
            });
        });
    });

    fetch("photos.json")
        .then(function (response) {
            if (!response.ok) throw new Error("Could not load photos.json");
            return response.json();
        })
        .then(function (data) {
            collection.replaceChildren();
            data.photos.forEach(function (photo) {
                const card = document.createElement("article");
                card.className = "photo-option-card";

                const link = document.createElement("a");
                link.className = "photo-option-link zoom";
                link.href = photo.src;
                link.dataset.gallery = "cambo-estate-photo-options";
                link.dataset.caption = photo.title + " — " + photo.description;

                const image = document.createElement("img");
                image.src = photo.src;
                image.alt = photo.alt;
                image.loading = "lazy";
                link.appendChild(image);

                const meta = document.createElement("div");
                meta.className = "photo-option-meta";

                const title = document.createElement("span");
                title.className = "photo-option-title";
                title.textContent = photo.title;

                const description = document.createElement("p");
                description.className = "photo-option-description";
                description.textContent = photo.description;

                meta.append(title, description);
                card.append(link, meta);
                collection.appendChild(card);
            });
            status.textContent = "";
        })
        .catch(function (error) {
            console.error(error);
            status.textContent = "The photo list could not be loaded. Please view this preview from the website or a local web server.";
        });
})();

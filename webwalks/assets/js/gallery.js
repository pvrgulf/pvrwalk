const galleryScriptUrl = document.currentScript && document.currentScript.src;
if (galleryScriptUrl && !window.CamboMediaPlayer) {
	const mediaPlayer = document.createElement("script");
	mediaPlayer.src = new URL("../../../assets/js/media-player.js?v=3", galleryScriptUrl).href;
	document.head.append(mediaPlayer);
}

document.addEventListener("DOMContentLoaded", () => {
	const dlg = document.querySelector("#gallery-viewer");
	if (!dlg) return;
	const img = dlg.querySelector("img"),
		cap = dlg.querySelector(".gallery-caption"),
		prev = dlg.querySelector(".gallery-prev"),
		next = dlg.querySelector(".gallery-next");
	let items = [],
		i = 0;
	function show() {
		const a = items[i];
		img.src = a.href;
		img.alt = a.dataset.caption || "";
		cap.textContent = a.dataset.caption || "";
		prev.hidden = next.hidden = items.length < 2;
	}
	document.addEventListener("click", (e) => {
		const a = e.target.closest("a[data-full-image]");
		if (!a) return;
		e.preventDefault();
		items = [...document.querySelectorAll("a[data-full-image]")].filter((x) => x.dataset.gallery === a.dataset.gallery);
		i = items.indexOf(a);
		show();
		dlg.showModal();
	});
	prev.addEventListener("click", () => {
		i = (i - 1 + items.length) % items.length;
		show();
	});
	next.addEventListener("click", () => {
		i = (i + 1) % items.length;
		show();
	});
	dlg.querySelector(".gallery-close").addEventListener("click", () => dlg.close());
	dlg.addEventListener("click", (e) => {
		if (e.target === dlg || e.target.classList.contains("gallery-dialog-inner")) dlg.close();
	});
	document.addEventListener("keydown", (e) => {
		if (!dlg.open) return;
		if (e.key === "ArrowLeft" && items.length > 1) prev.click();
		if (e.key === "ArrowRight" && items.length > 1) next.click();
	});
});

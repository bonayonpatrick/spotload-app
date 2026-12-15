(() => {
    const { spotify_track: spot, youtube_track: yt, bitrates } = JSON.parse(document.getElementById("buildSong").dataset.payload);
    const $ = id => document.getElementById(id);
    // tojson sorts object keys, so the server sends the format order (default first) separately
    const formats = JSON.parse($("buildSong").dataset.formats);
    const [button, albumArt, formatGroup, bitrateGroup, qualityGroup, errorBox] = ["download", "albumArt", "formatGroup", "bitrateGroup", "qualityGroup", "errorBox"].map($);
    const [useTitle, useAlbum] = [$("useSpotTitle"), $("useSpotAlbum")]; // both null without a Spotify track
    const buttonHtml = button.innerHTML;

    const FORMAT_INFO = {
        opus: { name: "Opus" },
        mp3: { name: "MP3" },
    };
    const RATE_NOTES = { "320": "Best", "256": "High", "128": "Balanced", "96": "Small", "64": "Tiny", "32": "Minimal" };
    const DEFAULT_RATE = "128";

    let format = formats[0];
    let bitrate = DEFAULT_RATE;
    let currentName = ""; // fallback file name, the server normally provides one

    // Combines artist names into a readable string.
    const joinNames = names => names.length < 2 ? names.join("") : `${names.slice(0, -1).join(", ")} and ${names.at(-1)}`;

    // Converts an object into URL query parameters.
    const query = payload => new URLSearchParams({ payload: JSON.stringify(payload) });

    const showError = message => { errorBox.hidden = !message; $("errorText").textContent = message || ""; };

    // Disables the download button and displays a loading message, or restores it.
    const setBusy = text => {
        button.disabled = Boolean(text);
        button.classList.toggle("is-busy", Boolean(text));
        button.innerHTML = text ? `<span class="spinner"></span><span id="busyText"></span>` : buttonHtml;
        if (text) setBusyText(text);
    };

    const setBusyText = text => { const el = $("busyText"); if (el) el.textContent = text; };

    // Reads the response while reporting progress: "Tagging…" while at 0% (the server is still working), "Downloading… N%" afterwards.
    async function readWithProgress(response) {
        const total = Number(response.headers.get("Content-Length")) || 0;
        if (!response.body) return response.blob();

        const chunks = [];
        let received = 0;
        const reader = response.body.getReader();
        for (;;) {
            const { done, value } = await reader.read();
            if (done) break;
            chunks.push(value);
            received += value.length;

            const percent = total ? Math.min(100, Math.floor(received / total * 100)) : 0;
            setBusyText(percent > 0 ? `Downloading… ${percent}%` : "Tagging…");
        }
        return new Blob(chunks, { type: response.headers.get("Content-Type") || "application/octet-stream" });
    }

    function toast(message, icon = "bi-check-circle-fill") {
        const el = document.createElement("div");
        el.className = "toast";
        el.innerHTML = `<i class="bi ${icon}"></i><span></span>`;
        el.lastChild.textContent = message;
        $("toastRegion").append(el);
        setTimeout(() => el.classList.add("is-leaving"), 4200);
        setTimeout(() => el.remove(), 4700);
    }

    // Builds a segmented control; each option is a radio, so keyboard and screen readers just work.
    function renderGroup(container, name, options, selected, onChange) {
        container.replaceChildren(...options.map(({ value, label, note }) => {
            const wrap = document.createElement("label");
            wrap.className = "seg";
            wrap.innerHTML = `<input type="radio" name="${name}" value="${value}"><span class="seg-body"><b></b><small></small></span>`;
            wrap.querySelector("b").textContent = label;
            wrap.querySelector("small").textContent = note || "";
            const radio = wrap.querySelector("input");
            radio.checked = value === selected;
            radio.addEventListener("change", () => onChange(value));
            return wrap;
        }));
    }

    // Updates the displayed track title, album information, artwork, and filename.
    // same naming rules as the server: Spotify artists, and the Spotify or YouTube title
    function render() {
        const title = spot && useTitle.checked ? spot.title : yt.title;
        const album = spot && useAlbum.checked ? spot : yt;

        albumArt.hidden = !album.album_art_url;
        if (album.album_art_url) {
            albumArt.src = album.album_art_url;
            $("coverGlow").style.backgroundImage = `url("${album.album_art_url}")`;
        }
        $("albumName").textContent = album.album || "Unknown album";
        $("trackTitle").textContent = title;
        currentName = `${joinNames((spot || yt).artists)} - ${title}.${format}`;
    }

    // Rebuilds the quality options for the selected format. Hidden when there is nothing to choose.
    function renderBitrates() {
        const rates = bitrates[format];
        if (!rates.includes(bitrate)) bitrate = rates.includes(DEFAULT_RATE) ? DEFAULT_RATE : rates[0];
        qualityGroup.hidden = rates.length < 2;
        renderGroup(bitrateGroup, "bitrate", rates.map(rate => ({ value: rate, label: `${rate}`, note: RATE_NOTES[rate] || "kbps" })), bitrate, value => { bitrate = value; });
    }

    function renderFormats() {
        const options = formats.map(value => ({ value, label: FORMAT_INFO[value]?.name || value.toUpperCase(), note: value === formats[0] ? "Recommended" : "" }));
        renderGroup(formatGroup, "format", options, format, value => { format = value; update(); });
    }

    function update() {
        renderBitrates();
        render();
    }

    // Sends an HTTP request and throws an error if the server responds unsuccessfully.
    async function fetchOrThrow(url, fallbackMessage) {
        const response = await fetch(url);
        if (!response.ok) throw new Error((await response.json().catch(() => ({}))).error || fallbackMessage);
        return response;
    }

    // Uses the file name chosen by the server (Content-Disposition), if there is one.
    function filenameFrom(response) {
        const header = response.headers.get("Content-Disposition") || "";
        const encoded = header.match(/filename\*=UTF-8''([^;]+)/i);
        if (encoded) { try { return decodeURIComponent(encoded[1]); } catch { /* fall through */ } }
        return header.match(/filename="?([^";]+)"?/i)?.[1] || "";
    }

    // Handles the complete download process: conversion, downloading, and saving.
    async function download() {
        showError("");
        try {
            setBusy("Converting…");
            const { download_url } = await (await fetchOrThrow(`/convert?${query({ youtube_track: yt, format, bitrate })}`, "Conversion failed.")).json();

            setBusy("Tagging…");
            const payload = { youtube_track: yt, download_url, format };
            if (spot) Object.assign(payload, { spotify_track: spot, use_spot_album: useAlbum.checked, use_spot_title: useTitle.checked });

            // fetch first so a failure shows here instead of replacing the page with a JSON error
            const response = await fetchOrThrow(`/download?${query(payload)}`, "Download failed.");
            const blob = await readWithProgress(response);
            const name = filenameFrom(response) || currentName;

            const link = Object.assign(document.createElement("a"), { href: URL.createObjectURL(blob), download: name });
            document.body.append(link);
            link.click();
            link.remove();
            setTimeout(() => URL.revokeObjectURL(link.href), 10000);

            toast("Download started");
        } catch (error) {
            showError(error instanceof TypeError ? "Network error. Please check your connection and try again." : error.message);
        } finally {
            setBusy("");
        }
    }

    [useTitle, useAlbum].forEach(input => input?.addEventListener("change", render));
    button.addEventListener("click", download);

    renderFormats();
    update();
})();

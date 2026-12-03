
(() => {
    const { spotify_track: spot, youtube_track: yt, bitrates } = JSON.parse(document.getElementById("buildSong").dataset.payload);
    const $ = id => document.getElementById(id);
    const [format, bitrate, button, albumArt] = ["musicFormat", "musicBitrate", "download", "albumArt"].map($);
    const [useTitle, useAlbum] = [$("useSpotTitle"), $("useSpotAlbum")]; // both null without a Spotify track
    const buttonHtml = button.innerHTML;

    // Combines artist names into a readable string.
    const joinNames = names => names.length < 2 ? names.join("") : `${names.slice(0, -1).join(", ")} and ${names.at(-1)}`;

    // Converts an object into URL query parameters.
    const query = payload => new URLSearchParams({ payload: JSON.stringify(payload) });

    // Disables the download button and displays a loading message, or restores it.
    const setBusy = text => { button.disabled = Boolean(text); button.innerHTML = text ? `<span class="spinner-border spinner-border-sm me-2"></span>${text}` : buttonHtml; };

    // Updates the displayed track title, album information, artwork, and filename.
    // Uses Spotify information when selected, otherwise uses YouTube information.
    // same naming rules as the server: Spotify artists, and the Spotify or YouTube title
    function render() {
        const title = spot && useTitle.checked ? spot.title : yt.title;
        const album = spot && useAlbum.checked ? spot : yt;

        albumArt.hidden = !album.album_art_url;
        if (album.album_art_url) albumArt.src = album.album_art_url;
        $("albumName").textContent = album.album || "Unknown";
        $("trackTitle").textContent = title;
        $("audioFilename").textContent = `${joinNames((spot || yt).artists)} - ${title}.${format.value}`;
    }

    // Rebuilds the bitrate dropdown based on the selected audio format.
    function renderBitrates() {
        bitrate.replaceChildren(...bitrates[format.value].map(rate => new Option(`${rate} kbps`, rate, rate === "128", rate === "128")));
    }

    // Sends an HTTP request and throws an error if the server responds unsuccessfully.
    async function fetchOrThrow(url, fallbackMessage) {
        const response = await fetch(url);
        if (!response.ok) throw new Error((await response.json().catch(() => ({}))).error || fallbackMessage);
        return response;
    }

    // Handles the complete download process: conversion, downloading, and saving.
    // Also handles errors and restores the download button afterward.
    async function download() {
        try {
            setBusy("Converting...");
            const { download_url } = await (await fetchOrThrow(`/convert?${query({ youtube_track: yt, format: format.value, bitrate: bitrate.value })}`, "Conversion failed.")).json();

            setBusy("Downloading...");
            const payload = { youtube_track: yt, download_url, format: format.value };
            if (spot) Object.assign(payload, { spotify_track: spot, use_spot_album: useAlbum.checked, use_spot_title: useTitle.checked });

            window.location.href = `/download?${query(payload)}`;
        } catch (error) {
            alert(error instanceof TypeError ? "Network error. Please try again." : error.message);
        } finally {
            setBusy("");
        }
    }

    format.addEventListener("change", () => { renderBitrates(); render(); });
    [useTitle, useAlbum].forEach(input => input?.addEventListener("change", render));
    button.addEventListener("click", download);

    renderBitrates();
    render();
})();

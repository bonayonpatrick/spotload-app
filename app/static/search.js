(() => {
    const form = document.getElementById("searchForm");
    const input = document.getElementById("searchInput");
    const clear = document.getElementById("clearBtn");
    const list = document.getElementById("trackList");
    const submit = form.querySelector(".btn-search");

    const syncClear = () => { clear.hidden = !input.value; };
    syncClear();
    input.addEventListener("input", syncClear);
    clear.addEventListener("click", () => { input.value = ""; syncClear(); input.focus(); });

    // "Change" on the selected-track card goes back to the previous step
    document.querySelectorAll("[data-back]").forEach(button => button.addEventListener("click", () => {
        if (history.length > 1) history.back(); else window.location.href = "/";
    }));

    // Placeholder rows shown while the next page loads
    function showSkeleton() {
        const row = `<li class="track-item skeleton"><div class="track-link"><div class="track-art track-art-md"></div><div class="track-info"><div class="sk-line w60"></div><div class="sk-line w35"></div></div></div></li>`;
        list.innerHTML = row.repeat(5);
        submit.classList.add("is-loading");
        submit.disabled = true;
    }

    form.addEventListener("submit", event => {
        event.preventDefault();
        const search = input.value.trim();
        if (!search) return input.focus();

        // keep the other parameters (the already selected track) and only change the search
        const params = new URLSearchParams(window.location.search);
        params.set("search", search);
        showSkeleton();
        window.location.search = params.toString();
    });

    // Opening a result also gives instant feedback
    list.addEventListener("click", event => {
        const item = event.target.closest(".track-item");
        if (item && event.target.closest("a")) item.classList.add("is-opening");
    });

    // Leaving through the back button restores the page from cache, so undo the loading state
    window.addEventListener("pageshow", event => {
        if (event.persisted) window.location.reload();
    });
})();

document.getElementById("searchForm").addEventListener("submit", event => {
    event.preventDefault();
    
    const input = document.getElementById("searchInput");
    const search = input.value.trim();
    if (!search) return input.focus();

    // keep the other parameters (the already selected track) and only change the search
    const params = new URLSearchParams(window.location.search);
    params.set("search", search);
    window.location.search = params.toString();
});

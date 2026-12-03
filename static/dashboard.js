// Display the search term
const params = new URLSearchParams(window.location.search);
const searchTerm = params.get("search");

if (searchTerm) {
    document.getElementById("search-message").textContent =
        "You searched for: " + searchTerm;
}

// Confirm before deleting a post
const deleteForms = document.querySelectorAll(".delete-form");

deleteForms.forEach(form => {
    form.addEventListener("submit", function(event) {
        const confirmed = confirm(
            "Are you sure you want to delete this post?"
        );

        if (!confirmed) {
            event.preventDefault();
        }
    });
});
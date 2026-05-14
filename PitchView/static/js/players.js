const searchInput = document.getElementById('player-search');
const posButtons  = document.querySelectorAll('.pos-btn');
const rows        = document.querySelectorAll('.player-row');
const noResults   = document.getElementById('no-results');

let activePosition = 'all';

function applyFilters() {
    const query = searchInput.value.toLowerCase().trim();
    let visibleCount = 0;

    rows.forEach(row => {
        const name     = row.dataset.name;
        const team     = row.dataset.team;
        const position = row.dataset.position;

        const matchesSearch   = name.includes(query) || team.includes(query);
        const matchesPosition = activePosition === 'all' || position === activePosition;

        if (matchesSearch && matchesPosition) {
            row.style.display = '';
            visibleCount++;
        } else {
            row.style.display = 'none';
        }
    });

    noResults.style.display = visibleCount === 0 ? 'block' : 'none';
}

searchInput.addEventListener('input', applyFilters);

posButtons.forEach(btn => {
    btn.addEventListener('click', () => {
        posButtons.forEach(b => b.classList.remove('active'));
        btn.classList.add('active');
        activePosition = btn.dataset.pos;
        applyFilters();
    });
});
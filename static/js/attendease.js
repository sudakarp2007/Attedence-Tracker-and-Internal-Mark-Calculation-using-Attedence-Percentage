document.addEventListener('input', (event) => {
  const search = event.target.closest('[data-filter]');
  if (!search) return;

  const table = document.getElementById(search.dataset.filter);
  if (!table) return;

  const query = search.value.trim().toLocaleLowerCase();
  for (const row of table.tBodies[0].rows) {
    row.hidden = !row.textContent.toLocaleLowerCase().includes(query);
  }
});

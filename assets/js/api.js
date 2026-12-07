// Helper AJAX: semua komunikasi ke backend memakai fetch + JSON
async function apiRequest(path, method = 'GET', body = null) {
  const opts = { method, headers: { 'Content-Type': 'application/json' }, credentials: 'same-origin' };
  if (body) opts.body = JSON.stringify(body);

  const res = await fetch(`/api${path}`, opts);

  // Server bisa membalas HTML (mis. error 500) atau halaman 404, bukan JSON.
  // Tanpa penanganan ini, res.json() gagal dan pesan errornya tidak jelas.
  let data;
  try {
    data = await res.json();
  } catch (e) {
    throw new Error(`Server membalas ${res.status} tanpa JSON`);
  }
  return data;
}

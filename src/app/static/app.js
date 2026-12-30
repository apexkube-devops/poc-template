// Calls the API from the page. Replace with the POC's own front end.
async function loadVersion() {
  const res = await fetch("/version");
  const data = await res.json();
  document.getElementById("title").textContent = data.app;
  document.getElementById("version").textContent = data.version;
}

document.getElementById("hello-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const name = document.getElementById("name").value;
  const res = await fetch(`/api/hello?name=${encodeURIComponent(name)}`);
  const data = await res.json();
  document.getElementById("result").textContent = data.message;
});

loadVersion();

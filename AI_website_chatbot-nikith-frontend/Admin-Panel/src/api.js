// Admin-Panel/src/api.js
//--------------------------------------------
// Global API BASE
//--------------------------------------------
const API = import.meta.env.VITE_API_BASE || "http://localhost:8000";

//--------------------------------------------
// Generic request helper
//--------------------------------------------
async function request(path, opts = {}) {
  const res = await fetch(`${API}${path}`, opts);

  // Handle non-200 responses
  if (!res.ok) {
    let text = "";
    try {
      text = await res.text();
    } catch {
      text = "Unknown error";
    }
    throw new Error(`HTTP ${res.status}: ${text}`);
  }

  // Parse JSON safely
  try {
    return await res.json();
  } catch {
    return null;
  }
}

//--------------------------------------------
// 📌 1. MULTIPART FILE UPLOAD
//     /upload
//--------------------------------------------
export async function uploadFile(file) {
  const form = new FormData();
  form.append("file", file); // Backend expects field name "file"

  const res = await fetch(`${API}/upload`, {
    method: "POST",
    body: form,
  });

  if (!res.ok) {
    const txt = await res.text();
    throw new Error(`Upload failed: ${res.status} ${txt}`);
  }

  return res.json();
}

//--------------------------------------------
// 📌 2. USE SERVER FILE PATH
//     /upload-path
//--------------------------------------------
export function uploadByPath(localPath) {
  return request("/upload-path", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ path: localPath }),
  });
}

//--------------------------------------------
// 📌 3. PROCESS FILE BY PATH (Chunk + Embed)
//     /process-file
//--------------------------------------------
export function processFileByPath(localPath) {
  return request("/process-file", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ path: localPath }),
  });
}

//--------------------------------------------
// 📌 4. START WEB CRAWL
//     /crawl
//--------------------------------------------
export function startCrawl(baseUrl) {
  return request("/crawl", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ baseUrl }),
  });
}

//--------------------------------------------
// Export helper
//--------------------------------------------
export { API };
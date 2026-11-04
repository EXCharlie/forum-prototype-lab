/**
 * 统一网络请求模块 (api.js)
 */
let token = localStorage.getItem('forum_token_v2') || '';

function getAuthToken() {
  return token;
}

function setAuthToken(newToken) {
  token = newToken;
  if (newToken) {
    localStorage.setItem('forum_token_v2', newToken);
  } else {
    localStorage.removeItem('forum_token_v2');
  }
}

async function api(path, options = {}) {
  const headers = { ...options.headers };
  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }

  const res = await fetch(path, { ...options, headers });
  const contentType = res.headers.get("content-type") || "";
  let data = {};
  if (contentType.includes("application/json")) {
    data = await res.json();
  } else {
    data = { detail: await res.text() };
  }

  if (!res.ok) {
    const err = new Error(data.detail || `请求失败 (${res.status})`);
    err.status = res.status;
    throw err;
  }
  return data;
}

function escapeHtml(text) {
  if (!text) return '';
  const div = document.createElement('div');
  div.innerText = text;
  return div.innerHTML;
}


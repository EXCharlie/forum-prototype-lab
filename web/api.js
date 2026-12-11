const SESSION_KEY = "campus_forum_session";

export const apiBase = (
  localStorage.getItem("api_base")
  || (location.port === "8000" ? location.origin : "http://localhost:8000")
).replace(/\/+$/, "");

function readSession() {
  try {
    const saved = JSON.parse(localStorage.getItem(SESSION_KEY));
    return saved?.access_token ? saved : null;
  } catch {
    return null;
  }
}

export let session = readSession();

export function setSession(user) {
  session = user;
  if (user) {
    localStorage.setItem(SESSION_KEY, JSON.stringify(user));
  } else {
    localStorage.removeItem(SESSION_KEY);
  }
}

export class ApiError extends Error {
  constructor(status, message) {
    super(message);
    this.status = status;
  }
}

function errorDetail(detail) {
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    return detail.map(({ loc, msg }) => [loc?.slice(1).join("."), msg].filter(Boolean).join("：")).join("；");
  }
  return "";
}

async function request(path, { method = "GET", json, form, auth = true } = {}) {
  const headers = { Accept: "application/json" };
  let body;
  if (auth && session) headers.Authorization = `Bearer ${session.access_token}`;
  if (json !== undefined) {
    headers["Content-Type"] = "application/json";
    body = JSON.stringify(json);
  } else if (form) {
    // fetch 会为 URLSearchParams 设置 application/x-www-form-urlencoded。
    body = new URLSearchParams(form);
  }

  let response;
  try {
    response = await fetch(`${apiBase}${path}`, { method, headers, body, cache: "no-store" });
  } catch {
    throw new ApiError(0, "无法连接到论坛服务，请确认后端已启动并允许当前页面访问。");
  }
  const data = await response.json().catch(() => null);
  if (!response.ok) {
    throw new ApiError(response.status, errorDetail(data?.detail) || `请求失败（HTTP ${response.status}）。`);
  }
  if (data === null) throw new ApiError(response.status, "服务器没有返回预期的 JSON 数据。");
  return data;
}

export const forumApi = {
  health: () => request("/api/health", { auth: false }),
  register: (json) => request("/api/register", { method: "POST", json, auth: false }),
  login: (form) => request("/api/login", { method: "POST", form, auth: false }),
  posts: () => request("/api/posts"),
  createPost: (json) => request("/api/posts", { method: "POST", json }),
  likePost: (postId) => request(`/api/posts/${postId}/like`, { method: "POST" }),
  comments: (postId) => request(`/api/posts/${postId}/comments`),
  createComment: (postId, json) => request(`/api/posts/${postId}/comments`, { method: "POST", json }),
  likeComment: (commentId) => request(`/api/comments/${commentId}/like`, { method: "POST" }),
};

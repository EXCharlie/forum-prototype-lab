import { createDemoApi } from "./demo-api.js";

export const demoMode = new URLSearchParams(location.search).get("mode") === "demo";

export const apiBase = (
  localStorage.getItem("api_base")
  || (location.port === "8000" ? location.origin : "http://localhost:8000")
).replace(/\/+$/, "");

const sessionStore = demoMode ? sessionStorage : localStorage;
const SESSION_KEY = demoMode ? "campus_forum_demo_session" : "campus_forum_session";

function readSession() {
  try {
    const saved = JSON.parse(sessionStore.getItem(SESSION_KEY));
    if (!saved?.access_token || (saved.apiBase && saved.apiBase !== apiBase)) return null;
    return saved;
  } catch {
    return null;
  }
}

export let session = readSession();

export function setSession(user) {
  session = user;
  if (user) {
    sessionStore.setItem(SESSION_KEY, JSON.stringify({ ...user, apiBase }));
  } else {
    sessionStore.removeItem(SESSION_KEY);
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

const liveApi = {
  health: () => request("/api/health", { auth: false }),
  async register(json) {
    const result = await request("/api/register", { method: "POST", json, auth: false });
    // 当前团队后端可能用 200 返回校验错误，只有带用户编号才表示创建成功。
    if (!Number.isInteger(result.user_id)) throw new ApiError(400, result.message || "注册失败。");
    return result;
  },
  login: (form) => request("/api/login", { method: "POST", form, auth: false }),
  posts: () => request("/api/posts"),
  createPost: (json) => request("/api/posts", { method: "POST", json }),
  likePost: (postId) => request(`/api/posts/${postId}/like`, { method: "POST" }),
  comments: (postId) => request(`/api/posts/${postId}/comments`),
  createComment: (postId, json) => request(`/api/posts/${postId}/comments`, { method: "POST", json }),
  likeComment: (commentId) => request(`/api/comments/${commentId}/like`, { method: "POST" }),
};

export const forumApi = demoMode ? createDemoApi(() => session, ApiError) : liveApi;

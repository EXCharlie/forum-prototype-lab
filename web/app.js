import { apiBase, forumApi, session, setSession } from "./api.js";

const byId = (id) => document.getElementById(id);
const authDialog = byId("auth-dialog");
const authForm = byId("auth-form");
const postDialog = byId("post-dialog");
const postForm = byId("post-form");
const postsElement = byId("posts");
const search = byId("search");

let authMode = "login";
let activeTopic = "";
let posts = [];
let postCards = new Map();
let feedState = "loading";
let feedRequest = 0;
let noticeTimer;

function feedback(element, message = "", error = false) {
  element.textContent = message;
  element.hidden = !message;
  element.classList.toggle("error", error);
}

function notice(message, error = false) {
  const element = byId("notice");
  feedback(element, message, error);
  clearTimeout(noticeTimer);
  noticeTimer = setTimeout(() => feedback(element), 6500);
}

function updateAccount() {
  byId("login").hidden = Boolean(session);
  byId("register").hidden = Boolean(session);
  byId("account").hidden = !session;
  byId("account").textContent = session?.nickname || session?.username || "";
  byId("logout").hidden = !session;
}

function setAuthMode(mode, message = "") {
  authMode = mode;
  const registering = mode === "register";
  byId("auth-title").textContent = registering ? "注册账号" : "登录校园广场";
  byId("nickname-field").hidden = !registering;
  authForm.elements.nickname.required = registering;
  authForm.elements.password.autocomplete = registering ? "new-password" : "current-password";
  byId("auth-submit").textContent = registering ? "注册账号" : "登录";
  byId("auth-switch").textContent = registering ? "已有账号？去登录" : "还没有账号？去注册";
  feedback(byId("auth-status"), message);
}

function openAuth(mode = "login", message = "") {
  if (!authDialog.open) authForm.reset();
  setAuthMode(mode, message);
  if (!authDialog.open) authDialog.showModal();
  authForm.elements.username.focus();
}

function requireLogin() {
  if (session) return true;
  openAuth("login", "请先登录再参与讨论。");
  return false;
}

async function submitAuth(event) {
  event.preventDefault();
  const button = byId("auth-submit");
  const fields = authForm.elements;
  const username = fields.username.value.trim();
  const password = fields.password.value;
  const nickname = fields.nickname.value.trim();
  const registering = authMode === "register";
  const status = byId("auth-status");
  if (username.length < 2 || (registering && !nickname)) {
    feedback(status, "请填写至少两个字符的用户名，注册时请填写昵称。", true);
    return;
  }
  button.disabled = true;
  byId("auth-switch").disabled = true;
  feedback(status, "正在提交…");
  try {
    if (registering) {
      await forumApi.register({ username, password, nickname });
      setAuthMode("login", "注册成功，请登录。");
      fields.password.value = "";
      fields.password.focus();
    } else {
      const user = await forumApi.login({ username, password });
      if (!user.access_token) throw new Error("登录响应中缺少访问令牌。");
      setSession(user);
      updateAccount();
      authDialog.close();
      notice(`欢迎，${user.nickname || username}。`);
      await loadPosts();
    }
  } catch (error) {
    feedback(status, error.message, true);
  } finally {
    button.disabled = false;
    byId("auth-switch").disabled = false;
  }
}

async function writeWithFeedback(button, action, showError = (message) => notice(message, true)) {
  if (!requireLogin() || button.disabled) return;
  button.disabled = true;
  try {
    await action();
  } catch (error) {
    if (error.status === 401) {
      setSession(null);
      updateAccount();
      openAuth("login", "登录已失效，请重新登录。");
    }
    showError(error.message);
  } finally {
    button.disabled = false;
  }
}

async function submitPost(event) {
  event.preventDefault();
  const fields = postForm.elements;
  const title = fields.title.value.trim();
  const content = fields.content.value.trim();
  const status = byId("post-status");
  if (!title || !content) {
    feedback(status, "请填写标题和正文。", true);
    return;
  }

  const tags = [...new Set(fields.tags.value.split(/[,，]/).map((tag) => tag.trim()).filter(Boolean))];
  await writeWithFeedback(byId("post-submit"), async () => {
    feedback(status, "正在发布…");
    await forumApi.createPost({ post_type: "normal", title, content, tags, images: [] });
    postForm.reset();
    postDialog.close();
    search.value = "";
    activeTopic = "";
    notice("帖子已发布。");
    await loadPosts();
  }, (message) => feedback(status, message, true));
}

function setLike(button, liked, count) {
  button.setAttribute("aria-pressed", String(Boolean(liked)));
  button.textContent = `${liked ? "♥" : "♡"} 赞 ${count ?? 0}`;
}

function bindLike(button, item, toggle) {
  setLike(button, item.has_liked, item.likes_count);
  button.addEventListener("click", () => writeWithFeedback(button, async () => {
    const result = await toggle(item.id);
    item.has_liked = result.liked;
    item.likes_count = result.likes_count;
    setLike(button, result.liked, result.likes_count);
  }));
}

function topicButton(tag) {
  const button = document.createElement("button");
  button.type = "button";
  button.className = "topic";
  button.textContent = tag ? `# ${tag}` : "全部";
  button.dataset.topic = tag;
  button.setAttribute("aria-pressed", String(tag === activeTopic));
  button.addEventListener("click", () => {
    activeTopic = tag && activeTopic !== tag ? tag : "";
    filterPosts();
  });
  return button;
}

function renderTopics() {
  const tags = new Set(posts.flatMap((post) => post.tags || []));
  byId("topics").replaceChildren(topicButton(""), ...[...tags].map(topicButton));
}

function filterPosts() {
  const keyword = search.value.trim().toLowerCase();
  for (const button of document.querySelectorAll("[data-topic]")) {
    button.setAttribute("aria-pressed", String(button.dataset.topic === activeTopic));
  }
  let visibleCount = 0;
  for (const post of posts) {
    const tags = post.tags || [];
    const searchableText = [post.title, post.content, ...tags].join(" ").toLowerCase();
    const matches = (!activeTopic || tags.includes(activeTopic)) && searchableText.includes(keyword);
    postCards.get(post.id).hidden = !matches;
    if (matches) visibleCount += 1;
  }
  if (feedState !== "ready") return;
  const message = !posts.length ? "还没有帖子，发起第一场讨论吧。" : "没有找到符合条件的帖子。";
  feedback(byId("feed-status"), visibleCount ? "" : message);
}

async function loadPosts() {
  const currentRequest = ++feedRequest;
  const status = byId("feed-status");
  feedState = "loading";
  byId("refresh").disabled = true;
  feedback(status, "正在加载帖子…");
  try {
    const latestPosts = await forumApi.posts();
    if (currentRequest !== feedRequest) return;
    if (!Array.isArray(latestPosts)) throw new Error("帖子接口没有返回列表。");
    const openComments = new Set(
      [...postCards].filter(([, card]) => !card.querySelector(".comments").hidden).map(([id]) => id),
    );
    posts = latestPosts;
    if (!posts.some((post) => (post.tags || []).includes(activeTopic))) activeTopic = "";
    postCards = new Map(posts.map((post) => [post.id, renderPost(post)]));
    postsElement.replaceChildren(...postCards.values());
    for (const id of openComments) postCards.get(id)?.querySelector(".open-comments").click();
    feedState = "ready";
    renderTopics();
    filterPosts();
  } catch (error) {
    let message = error.message;
    if ([404, 405].includes(error.status)) {
      const health = await forumApi.health().catch(() => null);
      if (health?.status === "ok") message = "后端已经启动，当前还未提供帖子接口。";
    }
    if (currentRequest !== feedRequest) return;
    feedState = "error";
    feedback(status, `${message} 服务地址：${apiBase}`, true);
  } finally {
    if (currentRequest === feedRequest) byId("refresh").disabled = false;
  }
}

function renderPost(post) {
  const card = byId("post-template").content.firstElementChild.cloneNode(true);
  const author = post.author_name || "匿名";
  const avatar = card.querySelector(".avatar");
  avatar.textContent = Array.from(author)[0];
  if (/^data:image\/(png|jpeg|webp|gif);base64,/i.test(post.author_avatar || "")) {
    const image = document.createElement("img");
    image.src = post.author_avatar;
    image.alt = "";
    image.loading = "lazy";
    image.addEventListener("load", () => avatar.replaceChildren(image), { once: true });
  }
  card.querySelector(".author").textContent = author;
  card.querySelector(".post-date").textContent = post.created_at || "";
  card.querySelector(".post-title").textContent = post.title || "无标题";
  card.querySelector(".post-content").textContent = post.content || "";
  card.querySelector(".post-tags").replaceChildren(...(post.tags || []).map((tag) => topicButton(tag)));
  bindLike(card.querySelector(".post-like"), post, forumApi.likePost);
  setupComments(card, post);
  return card;
}

function setupComments(card, post) {
  const panel = card.querySelector(".comments");
  const trigger = card.querySelector(".open-comments");
  const status = card.querySelector(".comment-status");
  const list = card.querySelector(".comment-list");
  const retry = card.querySelector(".retry-comments");
  const form = card.querySelector(".comment-form");
  const guestButton = card.querySelector(".login-to-comment");
  const errorBox = form.querySelector(".comment-error");
  const replyContext = form.querySelector(".reply-context");
  const input = form.elements.content_text;
  let loaded = false;
  let commentRequest = 0;
  let replyTarget = null;

  panel.id = `comments-${post.id}`;
  trigger.setAttribute("aria-controls", panel.id);
  const updateCount = () => { trigger.textContent = `评论 ${post.comments_count ?? 0}`; };
  updateCount();

  function selectReply(comment, parentId) {
    if (comment && !requireLogin()) return;
    replyTarget = comment ? { parentId, userId: comment.user_id } : null;
    replyContext.hidden = !replyTarget;
    replyContext.querySelector(".reply-name").textContent = comment ? `回复 ${comment.author_name}` : "";
    if (comment) input.focus();
  }

  async function fetchComments() {
    const currentRequest = ++commentRequest;
    retry.hidden = true;
    feedback(status, "正在加载评论…");
    try {
      const comments = await forumApi.comments(post.id);
      if (currentRequest !== commentRequest) return;
      if (!Array.isArray(comments)) throw new Error("评论接口没有返回列表。");
      list.replaceChildren(...comments.map((comment) => renderComment(comment, comment.id, selectReply)));
      loaded = true;
      feedback(status, comments.length ? "" : "还没有评论。");
    } catch (error) {
      if (currentRequest !== commentRequest) return;
      loaded = false;
      feedback(status, error.message, true);
      retry.hidden = false;
    }
  }

  trigger.addEventListener("click", () => {
    panel.hidden = !panel.hidden;
    trigger.setAttribute("aria-expanded", String(!panel.hidden));
    form.hidden = !session;
    guestButton.hidden = Boolean(session);
    if (!panel.hidden && !loaded) fetchComments();
  });
  retry.addEventListener("click", fetchComments);
  guestButton.addEventListener("click", () => openAuth());
  form.querySelector(".cancel-reply").addEventListener("click", () => {
    selectReply(null);
    input.focus();
  });
  form.addEventListener("submit", (event) => {
    event.preventDefault();
    const content = input.value.trim();
    if (!content) {
      feedback(errorBox, "请填写评论内容。", true);
      return;
    }
    writeWithFeedback(form.querySelector("[type=submit]"), async () => {
      feedback(errorBox, "正在发送…");
      await forumApi.createComment(post.id, {
        content_text: content,
        parent_id: replyTarget?.parentId ?? null,
        reply_to_user_id: replyTarget?.userId ?? null,
      });
      form.reset();
      selectReply(null);
      feedback(errorBox);
      post.comments_count = (post.comments_count ?? 0) + 1;
      updateCount();
      await fetchComments();
    }, (message) => feedback(errorBox, message, true));
  });
}

function renderComment(comment, rootId, selectReply) {
  const item = document.createElement("li");
  const author = document.createElement("strong");
  const time = document.createElement("span");
  const header = document.createElement("div");
  header.className = "comment-meta";
  author.textContent = comment.author_name || "匿名";
  time.textContent = comment.created_at || "";
  header.append(author, time);

  const body = document.createElement("p");
  body.className = "comment-content";
  const replyLabel = comment.reply_to_name ? `回复 ${comment.reply_to_name}：` : "";
  body.textContent = comment.is_deleted ? "该评论已删除。" : replyLabel + (comment.content_text || "");
  item.append(header, body);

  if (!comment.is_deleted) {
    const actions = document.createElement("div");
    actions.className = "comment-actions";
    const like = document.createElement("button");
    like.type = "button";
    bindLike(like, comment, forumApi.likeComment);
    const reply = document.createElement("button");
    reply.type = "button";
    reply.textContent = "回复";
    reply.addEventListener("click", () => selectReply(comment, rootId));
    actions.append(like, reply);
    item.append(actions);
  }

  if (comment.replies?.length) {
    const replies = document.createElement("ul");
    replies.className = "replies";
    replies.append(...comment.replies.map((child) => renderComment(child, rootId, selectReply)));
    item.append(replies);
  }
  return item;
}

byId("login").addEventListener("click", () => openAuth());
byId("register").addEventListener("click", () => openAuth("register"));
byId("logout").addEventListener("click", () => {
  setSession(null);
  updateAccount();
  notice("已退出登录。");
  loadPosts();
});
byId("new-post").addEventListener("click", () => {
  if (!requireLogin()) return;
  feedback(byId("post-status"));
  postDialog.showModal();
});
byId("auth-switch").addEventListener("click", () => setAuthMode(authMode === "login" ? "register" : "login"));
byId("refresh").addEventListener("click", loadPosts);
search.addEventListener("input", filterPosts);
authForm.addEventListener("submit", submitAuth);
postForm.addEventListener("submit", submitPost);

updateAccount();
renderTopics();
loadPosts();

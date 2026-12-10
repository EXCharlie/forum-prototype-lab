/**
 * 业务主控制器模块 (app.js)
 */

let currentUser = null;
let cachedFeedPosts = [];
let selectedImagesList = [];
let currentPostType = 'normal';
let activeChatPartnerId = null;
let commentAudioRecorder = new AudioRecorderController();
let lastKnownUnreadCount = 0;

// 初始化
window.addEventListener('DOMContentLoaded', async () => {
  if (getAuthToken()) {
    await refreshCurrentUser();
    startBackgroundWorkers();
  } else {
    updateNavUI();
  }
  loadPostsFeed();
});

// ==========================================
// 1. 用户认证与资料
// ==========================================
async function refreshCurrentUser() {
  if (!getAuthToken()) {
    updateNavUI();
    return;
  }
  try {
    currentUser = await api('/api/me');
    updateNavUI();
  } catch (err) {
    // 只有在服务端明确返回 401 (凭据失效或过期) 时才清除本地 Token
    // 严禁在页面切走、后台挂起或普通网络异常时把用户自动踢下线！
    if (err.status === 401) {
      setAuthToken('');
      currentUser = null;
      updateNavUI();
    }
  }
}

function updateNavUI() {
  const guestDiv = document.getElementById('nav-guest');
  const authDiv = document.getElementById('nav-auth');

  if (currentUser) {
    guestDiv.classList.add('hidden');
    authDiv.classList.remove('hidden');

    document.getElementById('nav-name').textContent = currentUser.nickname;
    document.getElementById('nav-subname').textContent = `@${currentUser.username}`;
    if (currentUser.avatar_base64) {
      document.getElementById('nav-avatar').src = currentUser.avatar_base64;
    }

    const dot = document.getElementById('user-status-dot');
    const txt = document.getElementById('user-status-text');
    if (currentUser.online_status === 'hidden') {
      dot.className = "w-2.5 h-2.5 rounded-full bg-amber-500";
      txt.textContent = "隐身模式";
    } else {
      dot.className = "w-2.5 h-2.5 rounded-full bg-emerald-500";
      txt.textContent = "在线";
    }

    const adminBtn = document.getElementById('nav-admin-btn');
    if (adminBtn) {
      if (currentUser.is_admin) {
        adminBtn.classList.remove('hidden');
      } else {
        adminBtn.classList.add('hidden');
      }
    }
  } else {
    guestDiv.classList.remove('hidden');
    authDiv.classList.add('hidden');
    const adminBtn = document.getElementById('nav-admin-btn');
    if (adminBtn) adminBtn.classList.add('hidden');
  }
}

async function handleOnlineStatusChange(newStatus) {
  document.getElementById('status-dropdown').classList.add('hidden');
  try {
    const res = await api(`/api/me/status?status_str=${newStatus}`, { method: 'POST' });
    currentUser.online_status = res.online_status;
    updateNavUI();
    loadPostsFeed(); // 状态改变会影响互惠查看他人状态的规则
    showToast(`在线状态已切换为: ${newStatus === 'online' ? '在线' : '隐身模式'}`, 'success');
  } catch (e) {
    showToast(e.message, 'error');
  }
}

async function handleUserLogout() {
  try {
    if (getAuthToken()) {
      await api('/api/logout', { method: 'POST' });
    }
  } catch (_) {}
  setAuthToken('');
  currentUser = null;
  updateNavUI();
  loadPostsFeed();
  showToast("已退出登录", "info");
}

let authMode = 'login';
function openAuthModal(mode) {
  authMode = mode;
  document.getElementById('auth-modal-title').textContent = mode === 'login' ? '账号登录' : '快速注册';
  document.getElementById('auth-submit-btn').textContent = mode === 'login' ? '立即登录' : '立即注册';
  document.getElementById('auth-switch-text').textContent = mode === 'login' ? '还没有账号？' : '已有账号？';
  document.getElementById('auth-switch-btn').textContent = mode === 'login' ? '立即注册' : '去登录';
  document.getElementById('auth-nickname-box').classList.toggle('hidden', mode === 'login');
  document.getElementById('auth-error').classList.add('hidden');
  openModal('auth-modal');
}

function toggleAuthMode() {
  openAuthModal(authMode === 'login' ? 'register' : 'login');
}

async function submitAuthForm(e) {
  e.preventDefault();
  const uname = document.getElementById('auth-username').value.trim();
  const pwd = document.getElementById('auth-password').value;
  const errEl = document.getElementById('auth-error');
  errEl.classList.add('hidden');

  try {
    if (authMode === 'register') {
      const nick = document.getElementById('auth-nickname').value.trim();
      await api('/api/register', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ username: uname, password: pwd, nickname: nick })
      });
      showToast("注册成功！正在为您自动登录...", "success");
    }

    const form = new URLSearchParams();
    form.append('username', uname);
    form.append('password', pwd);

    const res = await api('/api/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
      body: form
    });

    setAuthToken(res.access_token);
    closeModal('auth-modal');
    await refreshCurrentUser();
    startBackgroundWorkers();
    loadPostsFeed();
    showToast("登录成功！", "success");
  } catch (err) {
    errEl.textContent = err.message;
    errEl.classList.remove('hidden');
  }
}

// 个人资料与“我的帖子(含被删除)”
async function openProfileModal() {
  if (!currentUser) return;
  document.getElementById('edit-nickname').value = currentUser.nickname || '';
  document.getElementById('edit-bio').value = currentUser.bio || '';
  
  const extra = currentUser.extra_profile || {};
  document.getElementById('edit-constellation').value = extra.constellation || '';
  document.getElementById('edit-hobbies').value = Array.isArray(extra.hobbies) ? extra.hobbies.join(', ') : '';
  document.getElementById('edit-mbti').value = extra.mbti || '';

  document.getElementById('profile-following-cnt').textContent = currentUser.following_count || 0;
  document.getElementById('profile-followers-cnt').textContent = currentUser.followers_count || 0;

  await loadMyPostsList();
  openModal('profile-modal');
}

async function loadMyPostsList() {
  const container = document.getElementById('my-posts-list');
  container.innerHTML = `<p class="text-xs text-slate-400 py-3 text-center">正在读取发布的帖子...</p>`;
  try {
    const list = await api('/api/posts/me/my-posts');
    if (list.length === 0) {
      container.innerHTML = `<p class="text-xs text-slate-400 py-4 text-center">您还没有发布过帖子</p>`;
      return;
    }

    container.innerHTML = list.map(p => `
      <div class="p-3 bg-slate-50 border ${p.is_banned ? 'border-red-300 bg-red-50/50' : 'border-slate-200'} rounded-2xl flex items-center justify-between text-xs mb-2">
        <div class="flex-1 pr-3">
          <div class="flex items-center gap-2 mb-1">
            <span class="font-bold text-slate-800">${escapeHtml(p.title || '无标题动态')}</span>
            ${p.is_banned ? `<span class="bg-red-500 text-white text-[9px] px-1.5 py-0.5 rounded font-bold">⚠️ 已被管理员违规下架</span>` : `<span class="bg-emerald-100 text-emerald-700 text-[9px] px-1.5 py-0.5 rounded">正常公开</span>`}
          </div>
          <p class="text-[10px] text-slate-400">${p.created_at} • ${p.likes_count} 赞 • ${p.comments_count} 评论</p>
        </div>
        <button onclick="handleHardDeletePost(${p.id})" class="px-2.5 py-1 text-xs bg-red-100 hover:bg-red-200 text-red-700 rounded-xl font-medium shrink-0">
          彻底删除
        </button>
      </div>
    `).join('');
  } catch (err) {
    container.innerHTML = `<p class="text-xs text-red-500">${err.message}</p>`;
  }
}

async function handleHardDeletePost(postId) {
  if (!confirm("确定要彻底删除该帖子吗？删除后将无法恢复。")) return;
  try {
    await api(`/api/posts/${postId}`, { method: 'DELETE' });
    showToast("帖子已彻底删除", "success");
    await loadMyPostsList();
    loadPostsFeed();
  } catch (e) {
    showToast(e.message, 'error');
  }
}

async function saveProfileSettings(e) {
  e.preventDefault();
  try {
    const hobbiesStr = document.getElementById('edit-hobbies').value.trim();
    const hobbies = hobbiesStr ? hobbiesStr.split(/[,，]/).map(s => s.trim()).filter(Boolean) : [];

    await api('/api/me', {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        nickname: document.getElementById('edit-nickname').value.trim(),
        bio: document.getElementById('edit-bio').value.trim(),
        extra_profile: {
          constellation: document.getElementById('edit-constellation').value.trim(),
          hobbies: hobbies,
          mbti: document.getElementById('edit-mbti').value.trim()
        }
      })
    });

    showToast("资料保存成功！", "success");
    closeModal('profile-modal');
    await refreshCurrentUser();
    loadPostsFeed();
  } catch (err) {
    showToast(err.message, 'error');
  }
}

// 关注、粉丝、黑名单
async function showRelationsModal(type) {
  closeModal('profile-modal');
  const modal = document.getElementById('relation-modal');
  document.getElementById('relation-modal-title').textContent = type === 'following' ? '我关注的人' : '我的粉丝';
  const list = document.getElementById('relation-items');
  list.innerHTML = `<p class="text-xs text-slate-400 text-center py-4">载入中...</p>`;
  openModal('relation-modal');

  try {
    const data = await api(`/api/users/${currentUser.id}/${type}`);
    if (data.length === 0) {
      list.innerHTML = `<p class="text-xs text-slate-400 text-center py-6">暂无数据</p>`;
      return;
    }
    list.innerHTML = data.map(u => `
      <div class="flex items-center justify-between p-2 hover:bg-slate-50 rounded-xl">
        <div class="flex items-center space-x-2">
          <img src="${u.avatar || 'https://api.dicebear.com/7.x/identicon/svg?seed=' + u.username}" class="w-8 h-8 rounded-full object-cover">
          <div>
            <div class="flex items-center gap-1.5">
              <p class="text-xs font-bold text-slate-800">${escapeHtml(u.nickname)}</p>
              ${u.online_status === 'online' ? '<span title="在线" class="w-1.5 h-1.5 rounded-full bg-emerald-500"></span>' : (u.online_status === 'offline' ? '<span title="离线" class="w-1.5 h-1.5 rounded-full bg-slate-300"></span>' : '')}
            </div>
            <p class="text-[10px] text-slate-400">@${u.username}</p>
          </div>
        </div>
        <button onclick="startChatWith(${u.id}, '${escapeHtml(u.nickname)}')" class="px-2.5 py-1 text-[11px] bg-blue-50 text-blue-600 rounded-lg hover:bg-blue-100 font-medium">私信</button>
      </div>
    `).join('');
  } catch (e) {
    list.innerHTML = `<p class="text-xs text-red-500">${e.message}</p>`;
  }
}

async function openBlacklistModal() {
  closeModal('profile-modal');
  openModal('blacklist-modal');
  const container = document.getElementById('blacklist-items');
  container.innerHTML = `<p class="text-xs text-slate-400 text-center py-4">载入中...</p>`;
  try {
    const data = await api('/api/me/blacklist');
    if (data.length === 0) {
      container.innerHTML = `<p class="text-xs text-slate-400 text-center py-6">黑名单为空</p>`;
      return;
    }
    container.innerHTML = data.map(b => `
      <div class="flex items-center justify-between p-2.5 bg-slate-50 border border-slate-100 rounded-xl">
        <div class="flex items-center space-x-2">
          <img src="${b.avatar || 'https://api.dicebear.com/7.x/identicon/svg?seed=' + b.username}" class="w-7 h-7 rounded-full object-cover">
          <p class="text-xs font-bold text-slate-800">${escapeHtml(b.nickname)}</p>
        </div>
        <button onclick="handleBlockAction(${b.id}, '${escapeHtml(b.nickname)}')" class="px-2.5 py-1 text-[11px] bg-slate-200 hover:bg-slate-300 rounded-lg font-medium">解除拉黑</button>
      </div>
    `).join('');
  } catch (e) {
    container.innerHTML = `<p class="text-xs text-red-500">${e.message}</p>`;
  }
}

async function handleBlockAction(targetId, targetName) {
  if (!currentUser) return openAuthModal('login');
  if (!confirm(`确定要操作用户【${targetName}】的黑名单状态吗？`)) return;
  try {
    const res = await api(`/api/users/${targetId}/block`, { method: 'POST' });
    showToast(res.message, res.blocked ? 'error' : 'success');
    loadPostsFeed();
    if (!document.getElementById('blacklist-modal').classList.contains('hidden')) {
      openBlacklistModal();
    }
  } catch (err) {
    showToast(err.message, 'error');
  }
}

async function handleToggleFollow(targetId, btn) {
  if (!currentUser) return openAuthModal('login');
  try {
    const res = await api(`/api/users/${targetId}/follow`, { method: 'POST' });
    btn.textContent = res.following ? '已关注' : '+ 关注';
    btn.className = `text-[11px] px-2.5 py-0.5 rounded-full font-medium transition ${res.following ? 'bg-slate-100 text-slate-600' : 'bg-blue-50 text-blue-600'}`;
    showToast(res.following ? '关注成功！' : '已取消关注', 'success');
    await refreshCurrentUser();
  } catch (e) {
    showToast(e.message, 'error');
  }
}

// ==========================================
// 2. 帖子列表与交互
// ==========================================
async function loadPostsFeed() {
  const container = document.getElementById('posts-container');
  try {
    cachedFeedPosts = await api('/api/posts');
    if (cachedFeedPosts.length === 0) {
      container.innerHTML = `
        <div class="bg-white rounded-3xl p-16 text-center border border-slate-200 shadow-xs">
          <i class="fa-regular fa-comment-dots text-5xl text-slate-300 mb-3"></i>
          <p class="font-bold text-slate-700">暂无公开动态</p>
          <p class="text-xs text-slate-400 mt-1">发条帖子，开启校园交流吧！</p>
        </div>
      `;
      return;
    }
    container.innerHTML = cachedFeedPosts.map(p => renderPostItem(p)).join('');
  } catch (e) {
    container.innerHTML = `<div class="p-8 text-center text-red-500 text-sm">加载失败: ${e.message}</div>`;
  }
}

function renderPostItem(p) {
  const isAuthor = currentUser && currentUser.id === p.author_id;

  let statusBadge = '';
  if (p.author_status === 'online') {
    statusBadge = `<span title="当前在线" class="w-2 h-2 rounded-full bg-emerald-500 inline-block shadow-2xs"></span>`;
  } else if (p.author_status === 'offline') {
    statusBadge = `<span title="当前离线" class="w-2 h-2 rounded-full bg-slate-300 inline-block"></span>`;
  }

  let followBtn = '';
  if (!isAuthor && currentUser) {
    followBtn = `
      <button onclick="handleToggleFollow(${p.author_id}, this)" class="text-[11px] px-2.5 py-0.5 rounded-full font-medium transition ${p.is_following_author ? 'bg-slate-100 text-slate-600' : 'bg-blue-50 text-blue-600'}">
        ${p.is_following_author ? '已关注' : '+ 关注'}
      </button>
    `;
  }

  const tagsHtml = (p.tags || []).map(t => `<span class="text-[11px] bg-slate-100 text-slate-600 px-2 py-0.5 rounded-md font-medium"># ${escapeHtml(t)}</span>`).join('');

  let pollHtml = '';
  if (p.extra_data && p.extra_data.poll) {
    const poll = p.extra_data.poll;
    const canView = Boolean(poll.can_view_results);
    const totalVotes = poll.total_votes || 0;
    const myVote = poll.my_vote;
    const isAuthor = currentUser && currentUser.id === p.author_id;

    let headerBadge = '';
    if (poll.has_voted) {
      headerBadge = '<span class="text-[10px] bg-emerald-100 text-emerald-700 px-2 py-0.5 rounded-full font-medium flex items-center gap-1"><i class="fa-solid fa-circle-check"></i> 已投票</span>';
    } else if (isAuthor) {
      headerBadge = '<span class="text-[10px] bg-indigo-100 text-indigo-700 px-2 py-0.5 rounded-full font-medium flex items-center gap-1"><i class="fa-solid fa-crown text-[9px]"></i> 帖主查看</span>';
    } else {
      headerBadge = '<span class="text-[10px] bg-amber-50 text-amber-700 border border-amber-200/60 px-2 py-0.5 rounded-full font-medium flex items-center gap-1"><i class="fa-solid fa-lock text-[9px]"></i> 投票后解锁票数</span>';
    }

    pollHtml = `
      <div class="mt-3.5 p-4 bg-gradient-to-br from-indigo-50/70 to-blue-50/40 rounded-2xl border border-indigo-100 space-y-2.5">
        <div class="flex items-center justify-between text-xs">
          <div class="flex items-center gap-2 font-bold text-slate-800">
            <span class="text-indigo-600"><i class="fa-solid fa-square-poll-vertical text-sm"></i></span>
            <span>${escapeHtml(poll.question)}</span>
          </div>
          <div class="flex items-center gap-2 shrink-0">
            ${headerBadge}
            ${canView ? `<span class="text-[11px] text-slate-500 font-semibold">共 ${totalVotes} 票</span>` : ''}
          </div>
        </div>

        <div class="space-y-2 pt-0.5">
          ${poll.options.map((opt, idx) => {
            if (canView) {
              const count = (poll.votes && poll.votes[idx] !== undefined) ? poll.votes[idx] : 0;
              const pct = totalVotes > 0 ? Math.round((count / totalVotes) * 100) : 0;
              const isSelected = myVote === idx;
              return `
                <div class="relative overflow-hidden p-2.5 rounded-xl border ${isSelected ? 'border-indigo-500 bg-white shadow-2xs font-bold' : 'border-slate-200/90 bg-white/80'} text-xs flex justify-between items-center transition">
                  <div class="absolute inset-y-0 left-0 ${isSelected ? 'bg-indigo-100/70' : 'bg-slate-100/80'} transition-all duration-500" style="width: ${pct}%"></div>
                  <span class="relative z-10 flex items-center gap-2 text-slate-800">
                    ${isSelected ? '<i class="fa-solid fa-circle-check text-indigo-600"></i>' : '<span class="w-4 h-4 rounded-full border border-slate-300 inline-flex items-center justify-center text-[10px] text-slate-400 font-mono">' + (idx + 1) + '</span>'}
                    ${escapeHtml(opt)}
                  </span>
                  <span class="relative z-10 text-[11px] font-semibold ${isSelected ? 'text-indigo-700' : 'text-slate-500'}">
                    ${count} 票 (${pct}%)
                  </span>
                </div>
              `;
            } else {
              return `
                <div onclick="handleVoteOption(${p.id}, ${idx})" class="cursor-pointer group p-2.5 rounded-xl border border-slate-200 bg-white hover:border-indigo-400 hover:bg-indigo-50/50 text-xs flex justify-between items-center transition shadow-2xs">
                  <span class="flex items-center gap-2 text-slate-700 group-hover:text-indigo-900 font-medium">
                    <i class="fa-regular fa-circle text-slate-400 group-hover:text-indigo-600 transition"></i>
                    ${escapeHtml(opt)}
                  </span>
                  <span class="text-[10px] text-indigo-500 opacity-0 group-hover:opacity-100 transition font-medium flex items-center gap-0.5">
                    点击投票 <i class="fa-solid fa-arrow-right text-[8px]"></i>
                  </span>
                </div>
              `;
            }
          }).join('')}
        </div>

        ${!canView ? `
          <div class="text-[10px] text-slate-400 text-center pt-0.5 flex items-center justify-center gap-1">
            <i class="fa-solid fa-shield-halved text-[9px] text-indigo-400"></i>
            <span>防刷/防跟风规则：仅发布者或参与投票后的用户可见各选项实时票数</span>
          </div>
        ` : ''}
      </div>
    `;
  }

  let imageTrigger = '';
  if (p.has_images) {
    imageTrigger = `
      <div id="media-area-${p.id}" class="mt-3">
        <button onclick="loadImagesLazy(${p.id})" class="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-slate-100 hover:bg-slate-200 text-xs text-slate-700 font-medium transition">
          <i class="fa-regular fa-image text-blue-600"></i> <span>查看包含的 ${p.image_count} 张照片 (按需懒加载)</span>
        </button>
      </div>
    `;
  }

  return `
    <article class="bg-white rounded-3xl p-5 shadow-xs border border-slate-200 transition hover:shadow-sm">
      <div class="flex items-center justify-between mb-3">
        <div class="flex items-center space-x-2.5">
          <img src="${p.author_avatar || 'https://api.dicebear.com/7.x/identicon/svg?seed=' + p.author_name}" class="w-9 h-9 rounded-full object-cover border border-slate-100 bg-slate-50 cursor-pointer" onclick="startChatWith(${p.author_id}, '${escapeHtml(p.author_name)}')">
          <div>
            <div class="flex items-center gap-1.5">
              <h4 class="text-sm font-bold text-slate-900 leading-none">${escapeHtml(p.author_name)}</h4>
              ${statusBadge}
              ${followBtn}
            </div>
            <div class="flex items-center gap-2 text-[11px] text-slate-400 mt-1">
              <span>${p.created_at}</span>
              ${p.has_edits ? `<button onclick="openHistoryModal(${p.id})" class="text-blue-600 hover:underline"><i class="fa-solid fa-clock-rotate-left text-[9px]"></i> 已编辑</button>` : ''}
            </div>
          </div>
        </div>

        <div class="flex items-center space-x-1">
          ${currentUser && currentUser.is_admin ? `
            <button onclick="handleAdminBanPost(${p.id}, '${escapeHtml(p.title || '动态')}')" title="管理员下架此帖" class="text-xs text-red-600 hover:text-red-700 bg-red-50 hover:bg-red-100 px-2 py-0.5 rounded-md font-semibold transition flex items-center gap-1">
              <i class="fa-solid fa-ban"></i> 下架
            </button>
          ` : ''}
          ${!isAuthor ? `<button onclick="startChatWith(${p.author_id}, '${escapeHtml(p.author_name)}')" title="发私信" class="text-slate-400 hover:text-blue-600 p-1.5 text-xs"><i class="fa-regular fa-paper-plane"></i></button>` : ''}
          ${isAuthor ? `
            <button onclick="openEditModal(${p.id})" title="编辑帖子" class="text-slate-400 hover:text-blue-600 p-1.5 text-xs"><i class="fa-solid fa-pen-to-square"></i></button>
          ` : `
            <button onclick="handleBlockAction(${p.author_id}, '${escapeHtml(p.author_name)}')" title="拉黑作者" class="text-slate-400 hover:text-red-500 p-1.5 text-xs"><i class="fa-solid fa-user-slash"></i></button>
          `}
          <button onclick="openReportModal(${p.id})" title="举报" class="text-slate-400 hover:text-red-500 p-1.5 text-xs"><i class="fa-regular fa-flag"></i></button>
        </div>
      </div>

      ${p.title ? `<h3 class="text-base font-bold text-slate-900 mb-1.5">${escapeHtml(p.title)}</h3>` : ''}
      ${p.content ? `<p class="text-sm text-slate-700 whitespace-pre-line leading-relaxed">${escapeHtml(p.content)}</p>` : ''}

      ${pollHtml}
      ${imageTrigger}
      ${tagsHtml ? `<div class="mt-3 flex flex-wrap gap-1.5">${tagsHtml}</div>` : ''}

      <div class="mt-4 pt-3 border-t border-slate-100 flex items-center justify-between text-xs text-slate-500">
        <div class="flex items-center space-x-4">
          <button onclick="handlePostLike(${p.id}, this)" class="flex items-center gap-1.5 px-2.5 py-1 rounded-full transition ${p.has_liked ? 'text-red-500 font-semibold' : 'hover:bg-slate-100'}">
            <i class="${p.has_liked ? 'fa-solid' : 'fa-regular'} fa-heart"></i>
            <span class="like-cnt">${p.likes_count}</span>
          </button>
          
          <button onclick="toggleCommentsDrawer(${p.id})" class="flex items-center gap-1.5 px-2.5 py-1 rounded-full hover:bg-slate-100 transition">
            <i class="fa-regular fa-comment"></i>
            <span>${p.comments_count}</span>
          </button>

          <button onclick="handlePostBookmark(${p.id}, this)" class="flex items-center gap-1.5 px-2.5 py-1 rounded-full transition ${p.has_bookmarked ? 'text-amber-500 font-semibold' : 'hover:bg-slate-100'}">
            <i class="${p.has_bookmarked ? 'fa-solid' : 'fa-regular'} fa-bookmark"></i>
            <span>收藏</span>
          </button>
        </div>

        <button onclick="handleShareLink(${p.id})" class="flex items-center gap-1 hover:text-blue-600 px-2 py-1">
          <i class="fa-solid fa-share-nodes"></i> <span>分享</span>
        </button>
      </div>

      <!-- 评论抽屉 -->
      <div id="comments-drawer-${p.id}" class="hidden mt-4 pt-4 border-t border-slate-100">
        <div id="comments-list-${p.id}" class="space-y-3 mb-4"></div>
        <div class="bg-slate-50 p-3 rounded-2xl border border-slate-200 space-y-2">
          <div id="reply-tag-${p.id}" class="hidden text-xs text-blue-600 font-semibold flex justify-between items-center bg-blue-50 px-2 py-1 rounded-lg">
            <span id="reply-tag-text-${p.id}">回复 @用户</span>
            <button onclick="cancelReplyTarget(${p.id})" class="text-slate-400 hover:text-slate-600 text-sm">&times;</button>
          </div>
          <textarea id="comment-text-${p.id}" rows="2" placeholder="发条友善的评论...支持语音与图片" class="w-full px-3 py-2 border border-slate-200 rounded-xl text-xs bg-white focus:outline-none focus:ring-1 focus:ring-blue-500"></textarea>
          <div id="comment-media-preview-${p.id}" class="flex items-center gap-2 empty:hidden"></div>
          <div class="flex items-center justify-between pt-1">
            <div class="flex items-center space-x-2">
              <label class="cursor-pointer text-slate-500 hover:text-blue-600 p-1.5 text-sm" title="添加单张表情包或图片">
                <i class="fa-regular fa-image"></i>
                <input type="file" accept="image/*" onchange="handleCommentImageUpload(event, ${p.id})" class="hidden">
              </label>
              <button type="button" id="record-btn-${p.id}" onclick="handleVoiceRecord(${p.id})" class="text-slate-500 hover:text-red-500 p-1.5 text-sm" title="录制语音(限60s/1MB)">
                <i class="fa-solid fa-microphone"></i>
              </button>
              <span id="record-timer-${p.id}" class="text-[10px] font-bold text-red-500 hidden">0s / 60s</span>
            </div>
            <button onclick="submitComment(${p.id})" class="px-4 py-1.5 bg-blue-600 hover:bg-blue-700 text-white rounded-xl text-xs font-semibold shadow-xs">发送</button>
          </div>
        </div>
      </div>
    </article>
  `;
}

// 懒加载大图
async function loadImagesLazy(postId) {
  const area = document.getElementById(`media-area-${postId}`);
  area.innerHTML = `<span class="text-xs text-blue-600"><i class="fa-solid fa-spinner fa-spin mr-1"></i> 按需拉取大图数据中...</span>`;
  try {
    const detail = await api(`/api/posts/${postId}`);
    if (!detail.images || detail.images.length === 0) return;
    const gridCols = detail.images.length === 1 ? 'grid-cols-1' : (detail.images.length === 2 ? 'grid-cols-2' : 'grid-cols-3');
    area.innerHTML = `
      <div class="grid ${gridCols} gap-2 rounded-2xl overflow-hidden mt-1">
        ${detail.images.map(img => `
          <div class="relative group aspect-square bg-slate-100 overflow-hidden rounded-xl">
            <img src="${img.base64}" class="w-full h-full object-cover cursor-pointer hover:scale-105 transition" onclick="previewImageFullscreen('${img.base64}')">
            <span class="absolute bottom-1 right-1 bg-black/60 text-[9px] text-white px-1.5 py-0.5 rounded">${img.size_kb}KB</span>
          </div>
        `).join('')}
      </div>
    `;
  } catch (err) {
    area.innerHTML = `<span class="text-xs text-red-500">${err.message}</span>`;
  }
}

// 点赞、收藏、投票
async function handlePostLike(postId, btn) {
  if (!currentUser) return openAuthModal('login');
  try {
    const res = await api(`/api/posts/${postId}/like`, { method: 'POST' });
    btn.querySelector('.like-cnt').textContent = res.likes_count;
    const icon = btn.querySelector('i');
    if (res.liked) {
      btn.classList.add('text-red-500', 'font-semibold');
      icon.className = "fa-solid fa-heart";
    } else {
      btn.classList.remove('text-red-500', 'font-semibold');
      icon.className = "fa-regular fa-heart";
    }
  } catch (e) {
    showToast(e.message, 'error');
  }
}

async function handlePostBookmark(postId, btn) {
  if (!currentUser) return openAuthModal('login');
  try {
    const res = await api(`/api/posts/${postId}/bookmark`, { method: 'POST' });
    const icon = btn.querySelector('i');
    if (res.bookmarked) {
      btn.classList.add('text-amber-500', 'font-semibold');
      icon.className = "fa-solid fa-bookmark";
      showToast("已加入收藏", "success");
    } else {
      btn.classList.remove('text-amber-500', 'font-semibold');
      icon.className = "fa-regular fa-bookmark";
      showToast("已取消收藏");
    }
  } catch (e) {
    showToast(e.message, 'error');
  }
}

async function handleVoteOption(postId, optIdx) {
  if (!currentUser) return openAuthModal('login');
  try {
    const res = await api(`/api/posts/${postId}/vote`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ option_index: optIdx })
    });
    showToast("投票成功！票数已解锁", "success");
    // 立即更新本地帖子缓存中的投票数据并刷新渲染
    const post = cachedFeedPosts.find(p => p.id === postId);
    if (post && res.poll) {
      if (!post.extra_data) post.extra_data = {};
      post.extra_data.poll = res.poll;
      const container = document.getElementById('feed-container');
      if (container) {
        container.innerHTML = cachedFeedPosts.map(p => renderPostItem(p)).join('');
      }
    } else {
      loadPostsFeed();
    }
  } catch (e) {
    showToast(e.message, 'error');
  }
}

async function handleShareLink(postId) {
  if (navigator.clipboard) {
    await navigator.clipboard.writeText(window.location.href);
    showToast("帖子链接已复制到剪贴板！", "success");
  }
  try {
    await api(`/api/posts/${postId}/share`, { method: 'POST' });
  } catch (_) {}
}

function openReportModal(postId) {
  if (!currentUser) return openAuthModal('login');
  document.getElementById('report-post-id').value = postId;
  openModal('report-modal');
}

async function submitReportForm(e) {
  e.preventDefault();
  const pid = document.getElementById('report-post-id').value;
  const reason = document.getElementById('report-reason').value;
  try {
    await api(`/api/posts/${pid}/report`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ reason })
    });
    showToast("举报已提交，处理后将通过系统通知向您反馈！", "success");
    closeModal('report-modal');
  } catch (err) {
    showToast(err.message, 'error');
  }
}

// 发帖操作
function openPostModal() {
  if (!currentUser) return openAuthModal('login');
  selectedImagesList = [];
  renderImagesSelection();
  document.getElementById('post-title').value = '';
  document.getElementById('post-content').value = '';
  document.getElementById('post-tags').value = '';
  const pollCheck = document.getElementById('enable-poll');
  if (pollCheck) {
    pollCheck.checked = false;
    togglePollSection(false);
  }
  openModal('post-modal');
}

// 动态投票选项管理 (2-6个选项)
function togglePollSection(show) {
  const inputs = document.getElementById('poll-inputs');
  if (inputs) inputs.classList.toggle('hidden', !show);
  if (show) initPollOptions();
}

function initPollOptions() {
  const container = document.getElementById('poll-options-container');
  if (!container) return;
  container.innerHTML = `
    <div class="poll-opt-row flex items-center gap-2">
      <input type="text" placeholder="选项 1 (必填)" class="poll-opt-input flex-1 px-3 py-1.5 border border-slate-300 rounded-lg text-xs focus:ring-1 focus:ring-indigo-500 focus:outline-none">
    </div>
    <div class="poll-opt-row flex items-center gap-2">
      <input type="text" placeholder="选项 2 (必填)" class="poll-opt-input flex-1 px-3 py-1.5 border border-slate-300 rounded-lg text-xs focus:ring-1 focus:ring-indigo-500 focus:outline-none">
    </div>
  `;
  updatePollAddButtonState();
}

function addPollOptionRow() {
  const container = document.getElementById('poll-options-container');
  if (!container) return;
  const currentRows = container.querySelectorAll('.poll-opt-row');
  if (currentRows.length >= 6) return;

  const nextIdx = currentRows.length + 1;
  const div = document.createElement('div');
  div.className = 'poll-opt-row flex items-center gap-2';
  div.innerHTML = `
    <input type="text" placeholder="选项 ${nextIdx} (选填)" class="poll-opt-input flex-1 px-3 py-1.5 border border-slate-300 rounded-lg text-xs focus:ring-1 focus:ring-indigo-500 focus:outline-none">
    <button type="button" onclick="removePollOptionRow(this)" class="w-6 h-6 rounded-lg text-slate-400 hover:text-red-500 hover:bg-red-50 flex items-center justify-center text-xs transition" title="删除该选项">&times;</button>
  `;
  container.appendChild(div);
  updatePollAddButtonState();
}

function removePollOptionRow(btn) {
  const row = btn.closest('.poll-opt-row');
  const container = document.getElementById('poll-options-container');
  if (!row || !container) return;
  const rows = container.querySelectorAll('.poll-opt-row');
  if (rows.length <= 2) {
    showToast("投票至少保留 2 个选项", "error");
    return;
  }
  row.remove();
  updatePollOptionPlaceholders();
  updatePollAddButtonState();
}

function updatePollOptionPlaceholders() {
  const container = document.getElementById('poll-options-container');
  if (!container) return;
  const inputs = container.querySelectorAll('.poll-opt-input');
  inputs.forEach((input, i) => {
    input.placeholder = `选项 ${i + 1} ${i < 2 ? '(必填)' : '(选填)'}`;
  });
}

function updatePollAddButtonState() {
  const container = document.getElementById('poll-options-container');
  const addBtn = document.getElementById('add-poll-opt-btn');
  const countSpan = document.getElementById('poll-opt-count');
  if (!container || !addBtn) return;
  const count = container.querySelectorAll('.poll-opt-row').length;
  if (countSpan) countSpan.textContent = count;
  if (count >= 6) {
    addBtn.classList.add('opacity-40', 'cursor-not-allowed');
    addBtn.disabled = true;
  } else {
    addBtn.classList.remove('opacity-40', 'cursor-not-allowed');
    addBtn.disabled = false;
  }
}

function switchPostType(type) {
  currentPostType = type;
  document.getElementById('tab-normal-post').className = type === 'normal' ? "text-sm font-bold pb-1 border-b-2 border-blue-600 text-blue-600" : "text-sm font-semibold pb-1 border-b-2 border-transparent text-slate-400";
  document.getElementById('tab-share-post').className = type === 'share_link' ? "text-sm font-bold pb-1 border-b-2 border-blue-600 text-blue-600" : "text-sm font-semibold pb-1 border-b-2 border-transparent text-slate-400";
  document.getElementById('normal-post-fields').classList.toggle('hidden', type !== 'normal');
  document.getElementById('share-post-fields').classList.toggle('hidden', type !== 'share_link');

  if (type === 'share_link') {
    const sel = document.getElementById('share-target-post-id');
    sel.innerHTML = '<option value="">-- 请选择要引用的目标帖子 --</option>' + cachedFeedPosts.map(p => `
      <option value="${p.id}">#${p.id} ${escapeHtml(p.title || '无标题')} (作者: ${p.author_name})</option>
    `).join('');
  }
}

async function handleImagePick(e) {
  const files = Array.from(e.target.files);
  if (selectedImagesList.length + files.length > 9) {
    showToast("一次最多上传 9 张图片！", "error");
    return;
  }
  for (const f of files) {
    showToast(`正在智能压缩图片 (${f.name})...`);
    const res = await compressImageToMax600KB(f);
    selectedImagesList.push(res);
  }
  renderImagesSelection();
  e.target.value = '';
}

function renderImagesSelection() {
  const grid = document.getElementById('image-preview-grid');
  document.getElementById('image-count-indicator').textContent = `已选 ${selectedImagesList.length} / 9 张`;
  grid.innerHTML = selectedImagesList.map((img, i) => `
    <div class="relative group aspect-square rounded-xl overflow-hidden border border-slate-200">
      <img src="${img.base64}" class="w-full h-full object-cover">
      <span class="absolute bottom-1 right-1 bg-black/60 text-[9px] text-white px-1.5 py-0.5 rounded">${img.sizeKb}KB</span>
      <button type="button" onclick="selectedImagesList.splice(${i},1);renderImagesSelection()" class="absolute top-1 right-1 bg-red-600 text-white w-5 h-5 rounded-full flex items-center justify-center text-xs">&times;</button>
    </div>
  `).join('');
  document.getElementById('upload-image-btn').classList.toggle('hidden', selectedImagesList.length >= 9);
}

async function submitCreatePost(e) {
  e.preventDefault();
  const errEl = document.getElementById('post-error');
  errEl.classList.add('hidden');

  const tagsStr = document.getElementById('post-tags').value.trim();
  const tags = tagsStr ? tagsStr.split(/[\s,，]/).map(t => t.trim()).filter(Boolean) : [];

  let payload = { post_type: currentPostType, tags, extra_data: {} };

  if (currentPostType === 'normal') {
    const title = document.getElementById('post-title').value.trim();
    if (!title) {
      errEl.textContent = "常规帖子标题必填！";
      errEl.classList.remove('hidden');
      return;
    }
    payload.title = title;
    payload.content = document.getElementById('post-content').value.trim();
    payload.images = selectedImagesList.map(i => i.base64);

    if (document.getElementById('enable-poll').checked) {
      const q = document.getElementById('poll-question').value.trim();
      const optInputs = document.querySelectorAll('#poll-options-container .poll-opt-input');
      const opts = Array.from(optInputs).map(inp => inp.value.trim()).filter(Boolean);

      if (!q) {
        errEl.textContent = "投票主题不能为空！";
        errEl.classList.remove('hidden');
        return;
      }
      if (opts.length < 2) {
        errEl.textContent = "发起投票至少需要填写 2 个有效选项！";
        errEl.classList.remove('hidden');
        return;
      }
      if (opts.length > 6) {
        errEl.textContent = "投票选项不能超过 6 个！";
        errEl.classList.remove('hidden');
        return;
      }
      payload.extra_data["poll"] = { question: q, options: opts };
    }
  } else {
    const targetId = document.getElementById('share-target-post-id').value;
    if (!targetId) {
      errEl.textContent = "请选择引用的目标帖子！";
      errEl.classList.remove('hidden');
      return;
    }
    payload.target_post_id = parseInt(targetId);
    payload.content = document.getElementById('share-content').value.trim();
  }

  try {
    await api('/api/posts', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });
    showToast("帖子发布成功！", "success");
    closeModal('post-modal');
    loadPostsFeed();
  } catch (err) {
    errEl.textContent = err.message;
    errEl.classList.remove('hidden');
  }
}

// 帖子版本历史
async function openHistoryModal(postId) {
  const list = document.getElementById('history-list');
  list.innerHTML = `<p class="text-xs text-slate-400">查询修改记录中...</p>`;
  openModal('history-modal');
  try {
    const detail = await api(`/api/posts/${postId}`);
    if (!detail.edit_history || detail.edit_history.length === 0) {
      list.innerHTML = `<p class="text-xs text-slate-400">暂无版本修改记录</p>`;
      return;
    }
    list.innerHTML = detail.edit_history.map(h => `
      <div class="p-3.5 bg-slate-50 border border-slate-200 rounded-2xl space-y-1 text-xs">
        <div class="flex justify-between font-bold text-slate-700">
          <span>第 ${h.version} 次修改快照</span>
          <span class="text-slate-400 font-normal">${h.edited_at}</span>
        </div>
        <p class="font-semibold text-slate-800">历史标题: ${escapeHtml(h.previous_title || '无标题')}</p>
        <p class="text-slate-600 whitespace-pre-line">${escapeHtml(h.previous_content || '无正文')}</p>
      </div>
    `).join('');
  } catch (e) {
    list.innerHTML = `<p class="text-xs text-red-500">${e.message}</p>`;
  }
}

function openEditModal(postId) {
  const p = cachedFeedPosts.find(item => item.id === postId);
  if (!p) return;
  document.getElementById('edit-post-id').value = postId;
  document.getElementById('edit-post-title').value = p.title || '';
  document.getElementById('edit-post-content').value = p.content || '';
  openModal('edit-post-modal');
}

async function submitEditPost(e) {
  e.preventDefault();
  const pid = document.getElementById('edit-post-id').value;
  try {
    await api(`/api/posts/${pid}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        title: document.getElementById('edit-post-title').value.trim(),
        content: document.getElementById('edit-post-content').value.trim()
      })
    });
    showToast("帖子已更新并留痕！", "success");
    closeModal('edit-post-modal');
    loadPostsFeed();
  } catch (err) {
    showToast(err.message, 'error');
  }
}

// ==========================================
// 3. 抖音式多级评论
// ==========================================
const commentPayloads = {}; // { postId: { replyToId, replyToUserId, mediaBase64, voiceBase64, voiceDuration } }

function getCommentPayload(postId) {
  if (!commentPayloads[postId]) {
    commentPayloads[postId] = { replyToId: null, replyToUserId: null, mediaBase64: null, voiceBase64: null, voiceDuration: 0 };
  }
  return commentPayloads[postId];
}

async function toggleCommentsDrawer(postId) {
  const drawer = document.getElementById(`comments-drawer-${postId}`);
  drawer.classList.toggle('hidden');
  if (!drawer.classList.contains('hidden')) {
    await fetchComments(postId);
  }
}

async function fetchComments(postId) {
  const listEl = document.getElementById(`comments-list-${postId}`);
  try {
    const list = await api(`/api/posts/${postId}/comments`);
    if (list.length === 0) {
      listEl.innerHTML = `<p class="text-xs text-slate-400 text-center py-3">还没有评论，抢先占座！</p>`;
      return;
    }
    listEl.innerHTML = list.map(c => renderCommentNode(c, postId)).join('');
  } catch (e) {
    listEl.innerHTML = `<p class="text-xs text-red-500">${e.message}</p>`;
  }
}

function renderCommentNode(c, postId, isSub = false) {
  let voiceHtml = c.voice_base64 ? `
    <div class="mt-1 flex items-center gap-2 bg-blue-50 px-3 py-1.5 rounded-xl max-w-xs border border-blue-100">
      <audio controls src="${c.voice_base64}" class="h-6 w-44"></audio>
      <span class="text-[10px] text-blue-600 font-bold">${c.voice_duration ? Math.round(c.voice_duration) + 's' : '语音'}</span>
    </div>
  ` : '';

  let mediaHtml = c.media ? `
    <div class="mt-1.5 max-w-[130px] rounded-xl overflow-hidden border border-slate-200">
      <img src="${c.media.base64}" class="w-full h-auto cursor-pointer" onclick="previewImageFullscreen('${c.media.base64}')">
    </div>
  ` : '';

  let subReplies = (c.replies && c.replies.length > 0) ? `
    <div class="mt-2 pl-3 border-l-2 border-slate-100 space-y-2">
      ${c.replies.map(sub => renderCommentNode(sub, postId, true)).join('')}
    </div>
  ` : '';

  return `
    <div class="text-xs ${isSub ? 'pt-1' : 'p-2 bg-white rounded-2xl border border-slate-100'}">
      <div class="flex items-start justify-between">
        <div class="flex items-center space-x-2">
          <img src="${c.author_avatar || 'https://api.dicebear.com/7.x/identicon/svg?seed=' + c.author_name}" class="w-6 h-6 rounded-full object-cover">
          <span class="font-bold text-slate-800">${escapeHtml(c.author_name)}</span>
          ${c.reply_to_name ? `<span class="text-slate-400">回复 <span class="text-blue-600 font-semibold">@${escapeHtml(c.reply_to_name)}</span></span>` : ''}
          <span class="text-[10px] text-slate-400">${c.created_at}</span>
        </div>
        <button onclick="handleCommentLike(${c.id}, this)" class="flex items-center gap-1 text-[11px] ${c.has_liked ? 'text-red-500 font-bold' : 'text-slate-400'}">
          <i class="${c.has_liked ? 'fa-solid' : 'fa-regular'} fa-heart"></i>
          <span>${c.likes_count || 0}</span>
        </button>
      </div>

      ${c.content_text ? `<p class="mt-1 ml-8 text-slate-700 leading-relaxed">${escapeHtml(c.content_text)}</p>` : ''}
      <div class="ml-8">${voiceHtml}${mediaHtml}</div>

      <div class="ml-8 mt-1.5 flex items-center gap-3 text-[11px]">
        <button onclick="setCommentReplyTarget(${postId}, ${c.id}, ${c.user_id}, '${escapeHtml(c.author_name)}')" class="text-slate-400 hover:text-blue-600 font-semibold">回复</button>
        ${currentUser && currentUser.id !== c.user_id ? `<button onclick="handleBlockAction(${c.user_id}, '${escapeHtml(c.author_name)}')" class="text-slate-300 hover:text-red-500">拉黑</button>` : ''}
      </div>
      <div class="ml-8">${subReplies}</div>
    </div>
  `;
}

function setCommentReplyTarget(postId, commentId, userId, userName) {
  if (!currentUser) return openAuthModal('login');
  const p = getCommentPayload(postId);
  p.replyToId = commentId;
  p.replyToUserId = userId;
  document.getElementById(`reply-tag-text-${postId}`).textContent = `回复 @${userName}`;
  document.getElementById(`reply-tag-${postId}`).classList.remove('hidden');
  document.getElementById(`comment-text-${postId}`).focus();
}

function cancelReplyTarget(postId) {
  const p = getCommentPayload(postId);
  p.replyToId = null;
  p.replyToUserId = null;
  document.getElementById(`reply-tag-${postId}`).classList.add('hidden');
}

async function handleCommentImageUpload(e, postId) {
  const file = e.target.files[0];
  if (!file) return;
  showToast("正在智能压缩评论图片...");
  const res = await compressImageToMax600KB(file);
  const p = getCommentPayload(postId);
  p.mediaBase64 = res.base64;
  document.getElementById(`comment-media-preview-${postId}`).innerHTML = `
    <div class="relative border border-slate-200 rounded-lg overflow-hidden">
      <img src="${res.base64}" class="w-10 h-10 object-cover">
      <button onclick="getCommentPayload(${postId}).mediaBase64=null;this.parentElement.remove()" class="absolute top-0 right-0 bg-red-600 text-white w-4 h-4 rounded-full text-[10px]">&times;</button>
    </div>
  `;
  e.target.value = '';
}

function handleVoiceRecord(postId) {
  if (!currentUser) return openAuthModal('login');
  const btn = document.getElementById(`record-btn-${postId}`);
  const timer = document.getElementById(`record-timer-${postId}`);

  if (commentAudioRecorder.isRecording) {
    commentAudioRecorder.stop();
    btn.classList.remove('text-red-600', 'animate-pulse');
    timer.classList.add('hidden');
  } else {
    btn.classList.add('text-red-600', 'animate-pulse');
    timer.classList.remove('hidden');
    commentAudioRecorder.start(
      (sec) => { timer.textContent = `${sec}s / 60s`; },
      (audioData) => {
        btn.classList.remove('text-red-600', 'animate-pulse');
        timer.classList.add('hidden');
        const p = getCommentPayload(postId);
        p.voiceBase64 = audioData.base64;
        p.voiceDuration = audioData.duration;
        document.getElementById(`comment-media-preview-${postId}`).innerHTML += `
          <div class="flex items-center gap-1 bg-blue-50 px-2 py-1 rounded-lg border border-blue-200 text-[10px] text-blue-700">
            <i class="fa-solid fa-microphone"></i> <span>${audioData.duration}s</span>
          </div>
        `;
        showToast("语音录制就绪！", "success");
      },
      (err) => {
        btn.classList.remove('text-red-600', 'animate-pulse');
        timer.classList.add('hidden');
        showToast(err, 'error');
      }
    );
  }
}

async function submitComment(postId) {
  if (!currentUser) return openAuthModal('login');
  const text = document.getElementById(`comment-text-${postId}`).value.trim();
  const p = getCommentPayload(postId);

  if (!text && !p.mediaBase64 && !p.voiceBase64) {
    showToast("评论内容不能为空！必须至少包含文本、语音或图片的一种。", "error");
    return;
  }

  try {
    await api(`/api/posts/${postId}/comments`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        parent_id: p.replyToId,
        reply_to_user_id: p.replyToUserId,
        content_text: text || null,
        media_base64: p.mediaBase64 || null,
        voice_base64: p.voiceBase64 || null,
        voice_duration: p.voiceDuration || 0
      })
    });

    document.getElementById(`comment-text-${postId}`).value = '';
    cancelReplyTarget(postId);
    p.mediaBase64 = null;
    p.voiceBase64 = null;
    p.voiceDuration = 0;
    document.getElementById(`comment-media-preview-${postId}`).innerHTML = '';
    showToast("评论成功！", "success");
    await fetchComments(postId);
    loadPostsFeed();
  } catch (e) {
    showToast(e.message, 'error');
  }
}

async function handleCommentLike(commentId, btn) {
  if (!currentUser) return openAuthModal('login');
  try {
    const res = await api(`/api/comments/${commentId}/like`, { method: 'POST' });
    btn.querySelector('span').textContent = res.likes_count;
    const icon = btn.querySelector('i');
    if (res.liked) {
      btn.classList.add('text-red-500', 'font-bold');
      icon.className = "fa-solid fa-heart";
    } else {
      btn.classList.remove('text-red-500', 'font-bold');
      icon.className = "fa-regular fa-heart";
    }
  } catch (e) {
    showToast(e.message, 'error');
  }
}

// ==========================================
// 4. 私信与通知系统 (带右上角自动弹窗)
// ==========================================
function openMessagesDrawer() {
  if (!currentUser) return openAuthModal('login');
  document.getElementById('messages-drawer').classList.remove('translate-x-full');
  loadConversations();
}

function closeMessagesDrawer() {
  document.getElementById('messages-drawer').classList.add('translate-x-full');
}

async function loadConversations() {
  document.getElementById('conversation-list-view').classList.remove('hidden');
  document.getElementById('chat-detail-view').classList.add('hidden');
  document.getElementById('chat-back-btn').classList.add('hidden');
  document.getElementById('messages-header-title').textContent = "私信消息";

  const container = document.getElementById('conversation-list-view');
  try {
    const list = await api('/api/messages/conversations');
    if (list.length === 0) {
      container.innerHTML = `<p class="text-xs text-slate-400 text-center py-16">暂无私信往来</p>`;
      return;
    }
    container.innerHTML = list.map(c => `
      <div onclick="startChatWith(${c.partner_id}, '${escapeHtml(c.partner_name)}')" class="cursor-pointer p-3 bg-slate-50 hover:bg-slate-100 rounded-2xl flex items-center justify-between transition">
        <div class="flex items-center space-x-2.5 overflow-hidden">
          <img src="${c.partner_avatar || 'https://api.dicebear.com/7.x/identicon/svg?seed=' + c.partner_name}" class="w-10 h-10 rounded-full object-cover shrink-0">
          <div class="overflow-hidden">
            <div class="flex items-center gap-1.5">
              <p class="text-xs font-bold text-slate-800">${escapeHtml(c.partner_name)}</p>
              ${c.partner_status === 'online' ? '<span title="在线" class="w-1.5 h-1.5 rounded-full bg-emerald-500"></span>' : (c.partner_status === 'offline' ? '<span title="离线" class="w-1.5 h-1.5 rounded-full bg-slate-300"></span>' : '')}
            </div>
            <p class="text-[11px] text-slate-500 truncate mt-0.5">${escapeHtml(c.last_message)}</p>
          </div>
        </div>
        <div class="text-right shrink-0">
          <p class="text-[10px] text-slate-400">${c.last_time}</p>
          ${c.unread ? `<span class="inline-block w-2 h-2 rounded-full bg-blue-600 mt-1"></span>` : ''}
        </div>
      </div>
    `).join('');
  } catch (e) {
    container.innerHTML = `<p class="text-xs text-red-500 p-4">${e.message}</p>`;
  }
}

async function startChatWith(partnerId, partnerName) {
  if (!currentUser) return openAuthModal('login');
  activeChatPartnerId = partnerId;
  document.getElementById('conversation-list-view').classList.add('hidden');
  document.getElementById('chat-detail-view').classList.remove('hidden');
  document.getElementById('chat-back-btn').classList.remove('hidden');
  document.getElementById('messages-header-title').textContent = `与 ${partnerName} 聊天中`;

  if (document.getElementById('messages-drawer').classList.contains('translate-x-full')) {
    document.getElementById('messages-drawer').classList.remove('translate-x-full');
  }
  closeModal('relation-modal');
  await loadChatStream(partnerId);
}

async function loadChatStream(partnerId) {
  const stream = document.getElementById('chat-message-stream');
  try {
    const msgs = await api(`/api/messages/${partnerId}`);
    if (msgs.length === 0) {
      stream.innerHTML = `<p class="text-xs text-slate-400 text-center py-8">向对方打个招呼吧 👋</p>`;
      return;
    }
    stream.innerHTML = msgs.map(m => `
      <div class="flex flex-col ${m.is_self ? 'items-end' : 'items-start'} mb-3">
        <div class="max-w-[75%] px-3.5 py-2 rounded-2xl text-xs ${m.is_self ? 'bg-blue-600 text-white rounded-br-xs' : 'bg-white text-slate-800 border border-slate-200 rounded-bl-xs shadow-xs'}">
          ${escapeHtml(m.content_text || '')}
        </div>
        <span class="text-[9px] text-slate-400 mt-0.5 px-1">${m.created_at}</span>
      </div>
    `).join('');
    stream.scrollTop = stream.scrollHeight;
  } catch (e) {
    stream.innerHTML = `<p class="text-xs text-red-500">${e.message}</p>`;
  }
}

async function submitDirectMessage(e) {
  e.preventDefault();
  if (!activeChatPartnerId) return;
  const input = document.getElementById('chat-input-text');
  const text = input.value.trim();
  if (!text) return;

  try {
    await api(`/api/messages/${activeChatPartnerId}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ content_text: text })
    });
    input.value = '';
    await loadChatStream(activeChatPartnerId);
  } catch (e) {
    showToast(e.message, 'error');
  }
}

// 通知中心面板
async function openNotificationsModal() {
  if (!currentUser) return openAuthModal('login');
  openModal('notifications-modal');
  const container = document.getElementById('notifications-list');
  container.innerHTML = `<p class="text-xs text-slate-400 text-center py-4">载入通知中...</p>`;

  try {
    const list = await api('/api/notifications');
    if (list.length === 0) {
      container.innerHTML = `<p class="text-xs text-slate-400 text-center py-8">暂无系统或互动通知</p>`;
      return;
    }
    container.innerHTML = list.map(n => `
      <div class="p-3 bg-slate-50 border border-slate-200 rounded-2xl space-y-1 text-xs mb-2">
        <div class="flex justify-between font-bold text-slate-800">
          <span>${escapeHtml(n.title)}</span>
          <span class="text-[10px] text-slate-400 font-normal">${n.created_at}</span>
        </div>
        <p class="text-slate-600 leading-relaxed">${escapeHtml(n.content)}</p>
      </div>
    `).join('');

    // 全部标为已读
    await api('/api/notifications/read-all', { method: 'POST' });
    document.getElementById('notif-badge').classList.add('hidden');
  } catch (e) {
    container.innerHTML = `<p class="text-xs text-red-500">${e.message}</p>`;
  }
}

// ==========================================
// 9. 后台定时任务：心跳保活与通知轮询 (多标签页防重与低功耗优化)
// ==========================================
let heartbeatTimer = null;
let notificationTimer = null;

// 发送心跳 (带 20s 跨标签锁，防止开多个网页导致反复轰炸服务器)
async function sendHeartbeatThrottled() {
  if (!getAuthToken() || !currentUser) return;

  const now = Date.now();
  const lastHeartbeat = parseInt(localStorage.getItem('forum_last_heartbeat') || '0', 10);
  
  // ⚡️ 跨多网页标签页互斥机制：若任意标签页在 20 秒内刚发过心跳，当前标签页直接跳过！
  if (now - lastHeartbeat < 20000) {
    return;
  }

  localStorage.setItem('forum_last_heartbeat', String(now));
  try {
    await api('/api/heartbeat', { method: 'POST' });
  } catch (_) {}
}

// 页面可见性监听 (Page Visibility API)：切回当前网页时立即唤醒并同步
document.addEventListener('visibilitychange', () => {
  if (!document.hidden && getAuthToken() && currentUser) {
    sendHeartbeatThrottled();
    pollNotificationsOnce();
  }
});

function startBackgroundWorkers() {
  if (heartbeatTimer) clearInterval(heartbeatTimer);
  if (notificationTimer) clearInterval(notificationTimer);

  // 1. 心跳定时器：每 25 秒触发一次检查 (超时阈值为 60 秒)
  heartbeatTimer = setInterval(sendHeartbeatThrottled, 25000);
  sendHeartbeatThrottled();

  // 2. 通知轮询器：每 5 秒一次
  notificationTimer = setInterval(pollNotificationsOnce, 5000);
  pollNotificationsOnce();
}

async function pollNotificationsOnce() {
  if (!getAuthToken() || !currentUser || document.hidden) return;
  try {
    const data = await api('/api/notifications/unread-count');
    const badge = document.getElementById('msg-badge');
    const notifBadge = document.getElementById('notif-badge');

    if (data.unread_messages > 0) {
      badge.classList.remove('hidden');
    } else {
      badge.classList.add('hidden');
    }

    if (data.unread_notifications > 0) {
      notifBadge.classList.remove('hidden');
    } else {
      notifBadge.classList.add('hidden');
    }

    // 发现新消息或新通知时，弹出右上角提示！
    if (data.total_unread > lastKnownUnreadCount) {
      if (data.latest_notification) {
        showToast(data.latest_notification.content, 'notice', data.latest_notification.title);
      } else if (data.unread_messages > 0) {
        showToast("您收到了新的私信消息，点击右上角查看", 'message', "新私信提醒");
      }
    }
    lastKnownUnreadCount = data.total_unread;

    // 如果当前正开着聊天窗口，顺手刷新一下当前聊天流
    if (activeChatPartnerId && !document.getElementById('chat-detail-view').classList.contains('hidden')) {
      await loadChatStream(activeChatPartnerId);
    }
  } catch (_) {}
}

// ==========================================
// 10. 管理员后台与违规处理
// ==========================================
async function openAdminModal() {
  openModal('admin-modal');
  await loadAdminReports();
}

async function loadAdminReports() {
  const listEl = document.getElementById('admin-reports-list');
  const countEl = document.getElementById('admin-report-count');
  listEl.innerHTML = '<p class="text-xs text-slate-400 text-center py-6">正在加载工单...</p>';

  try {
    const reports = await api('/api/admin/reports');
    const pendingReports = reports.filter(r => r.status === 'pending');
    countEl.textContent = pendingReports.length;

    if (reports.length === 0) {
      listEl.innerHTML = '<p class="text-xs text-slate-400 text-center py-8">暂无任何举报工单</p>';
      return;
    }

    listEl.innerHTML = reports.map(r => `
      <div class="p-3.5 rounded-2xl border ${r.status === 'pending' ? 'border-red-200 bg-red-50/30' : 'border-slate-100 bg-slate-50'} text-xs space-y-2">
        <div class="flex items-center justify-between">
          <div class="flex items-center gap-2">
            <span class="px-2 py-0.5 rounded-md font-bold text-[10px] ${r.status === 'pending' ? 'bg-red-100 text-red-700' : 'bg-slate-200 text-slate-600'}">
              ${r.status === 'pending' ? '待处理' : '已处理'}
            </span>
            <span class="font-bold text-slate-800">工单 #${r.id}</span>
          </div>
          <span class="text-[10px] text-slate-400">${r.created_at}</span>
        </div>

        <div class="text-slate-700">
          <span class="text-slate-400">举报理由：</span>
          <span class="font-medium text-red-600">${escapeHtml(r.reason)}</span>
        </div>

        <div class="text-slate-500 text-[11px]">
          关联帖子 ID: <span class="font-mono text-blue-600">#${r.post_id}</span> | 举报人 ID: <span class="font-mono">${r.reporter_id}</span>
        </div>

        ${r.status === 'pending' ? `
          <div class="pt-2 border-t border-slate-100 flex items-center justify-end gap-2">
            <button onclick="handleProcessReport(${r.id}, 'ignore')" class="px-3 py-1 bg-slate-200 hover:bg-slate-300 text-slate-700 rounded-lg text-xs font-medium transition">
              合规驳回
            </button>
            <button onclick="handleProcessReport(${r.id}, 'ban_post')" class="px-3 py-1 bg-red-600 hover:bg-red-700 text-white rounded-lg text-xs font-semibold shadow-xs transition">
              违规下架该帖并扣罚通知
            </button>
          </div>
        ` : `
          <div class="text-[11px] text-slate-400 bg-white/60 p-2 rounded-lg">
            管理员反馈：${escapeHtml(r.admin_feedback || '已处理完毕')}
          </div>
        `}
      </div>
    `).join('');
  } catch (err) {
    listEl.innerHTML = `<p class="text-xs text-red-500 text-center py-6">${escapeHtml(err.message)}</p>`;
  }
}

async function handleProcessReport(reportId, action) {
  const promptText = action === 'ban_post' 
    ? '请输入对违规帖子的下架处理理由 (作者和举报人均会收到通知)：' 
    : '请输入驳回/处理反馈理由：';
  const defaultFeedback = action === 'ban_post' ? '经社区核实，该帖子含有违规引流/代写代考信息，予以强制下架。' : '经社区核查，该内容未违反社区守则。';

  const feedback = prompt(promptText, defaultFeedback);
  if (!feedback) return;

  try {
    await api(`/api/admin/reports/${reportId}/process`, {
      method: 'POST',
      body: JSON.stringify({
        action: action,
        feedback: feedback.trim()
      })
    });
    showToast('举报工单已处理，双方已送达系统通知！');
    await loadAdminReports();
    await loadPostsFeed();
  } catch (err) {
    showToast(err.message, 'error');
  }
}

async function handleAdminBanPost(postId, postTitle) {
  const reason = prompt(`【管理员下架】请输入下架帖子《${postTitle}》的具体原因：`, '违反校园社区文明交流规范');
  if (!reason) return;

  try {
    await api(`/api/admin/posts/${postId}/ban`, {
      method: 'POST',
      body: JSON.stringify({ reason: reason.trim() })
    });
    showToast(`帖子已成功下架，并已向作者下发扣罚通知！`);
    await loadPostsFeed();
  } catch (err) {
    showToast(err.message, 'error');
  }
}


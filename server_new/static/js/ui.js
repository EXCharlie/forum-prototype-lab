/**
 * UI 交互与通知弹窗模块 (ui.js)
 */

// 右上角浮动 Toast 弹窗（特别针对新消息、新点赞、新评论）
function showToast(msg, type = 'info', title = null) {
  const box = document.getElementById('toast-box');
  if (!box) return;

  const toast = document.createElement('div');
  const bg = type === 'success' ? 'bg-emerald-600' : (type === 'error' ? 'bg-red-600' : 'bg-slate-900');
  
  toast.className = `${bg} text-white text-xs px-4 py-3 rounded-2xl shadow-xl toast-slide-in flex items-start gap-2.5 pointer-events-auto border border-white/10 max-w-sm`;
  
  let icon = '<i class="fa-solid fa-circle-info mt-0.5"></i>';
  if (type === 'success') icon = '<i class="fa-solid fa-circle-check mt-0.5"></i>';
  if (type === 'error') icon = '<i class="fa-solid fa-triangle-exclamation mt-0.5"></i>';
  if (type === 'message') icon = '<i class="fa-regular fa-paper-plane text-blue-300 mt-0.5"></i>';
  if (type === 'notice') icon = '<i class="fa-solid fa-bell text-amber-300 mt-0.5"></i>';

  toast.innerHTML = `
    ${icon}
    <div class="flex-1">
      ${title ? `<p class="font-bold text-white text-xs mb-0.5">${escapeHtml(title)}</p>` : ''}
      <p class="text-slate-100 leading-snug">${escapeHtml(msg)}</p>
    </div>
    <button onclick="this.parentElement.remove()" class="text-white/60 hover:text-white ml-1">&times;</button>
  `;

  box.appendChild(toast);
  setTimeout(() => {
    if (toast.parentElement) toast.remove();
  }, 4500);
}

// 模态框通用控制
function openModal(modalId) {
  const el = document.getElementById(modalId);
  if (el) el.classList.remove('hidden');
}

function closeModal(modalId) {
  const el = document.getElementById(modalId);
  if (el) el.classList.add('hidden');
}

// 全屏预览图片
function previewImageFullscreen(src) {
  const w = window.open("");
  w.document.write(`
    <body style="margin:0;background:#0f172a;display:flex;align-items:center;justify-content:center;height:100vh;">
      <img src="${src}" style="max-width:95%;max-height:95%;border-radius:12px;box-shadow:0 20px 25px -5px rgba(0,0,0,0.5);">
    </body>
  `);
}


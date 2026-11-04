// 全局状态
let currentTab = 'query';

// DOM 页面初始化
document.addEventListener('DOMContentLoaded', () => {
    loadAllStudents();
});

// 1. 标签页切换
function switchTab(tabId) {
    currentTab = tabId;
    const tabs = ['query', 'score', 'student', 'roster'];

    tabs.forEach(tab => {
        const btn = document.getElementById(`tab-btn-${tab}`);
        const panel = document.getElementById(`panel-${tab}`);

        if (btn && panel) {
            if (tab === tabId) {
                btn.className = 'px-4 py-2.5 border-b-2 border-emerald-600 text-emerald-600 flex items-center gap-2 transition';
                panel.classList.remove('hidden');
            } else {
                btn.className = 'px-4 py-2.5 border-b-2 border-transparent text-slate-500 hover:text-slate-800 flex items-center gap-2 transition';
                panel.classList.add('hidden');
            }
        }
    });

    if (tabId === 'roster') {
        loadAllStudents();
    }
}

// 2. 成绩单查询 (对应原代码操作 3)
async function handleQueryStudent(e) {
    if (e) e.preventDefault();
    const keywordInput = document.getElementById('query-keyword');
    const keyword = keywordInput ? keywordInput.value.trim() : '';

    if (!keyword) {
        showToast('请输入要查询的学号或姓名', 'warning');
        return;
    }

    const resultBox = document.getElementById('query-result-box');
    const emptyBox = document.getElementById('query-empty-box');
    const emptyMsg = document.getElementById('query-empty-msg');

    try {
        const res = await fetch(`/api/students/query?keyword=${encodeURIComponent(keyword)}`);

        if (res.status === 404) {
            if (resultBox) resultBox.classList.add('hidden');
            if (emptyBox) {
                emptyBox.classList.remove('hidden');
                if (emptyMsg) emptyMsg.textContent = `未找到学号或姓名包含【${keyword}】的学生信息`;
            }
            return;
        }

        if (!res.ok) {
            const err = await res.json();
            throw new Error(err.detail || '查询失败');
        }

        const data = await res.json();
        renderQueryResult(data);
        if (resultBox) resultBox.classList.remove('hidden');
        if (emptyBox) emptyBox.classList.add('hidden');
    } catch (err) {
        showToast(err.message, 'error');
    }
}

function renderQueryResult(data) {
    const nameEl = document.getElementById('res-student-name');
    const idEl = document.getElementById('res-student-id');
    const avatarEl = document.getElementById('res-avatar-initial');
    const countEl = document.getElementById('res-subject-count');
    const totalEl = document.getElementById('res-total-score');
    const avgEl = document.getElementById('res-avg-score');
    const tbody = document.getElementById('res-scores-tbody');

    if (nameEl) nameEl.textContent = data.name || '-';
    if (idEl) idEl.textContent = data.id || data.student_id || '-';
    if (avatarEl) avatarEl.textContent = data.name ? data.name[0] : '生';
    if (countEl) countEl.textContent = (data.scores ? data.scores.length : 0) + ' 门';
    if (totalEl) totalEl.textContent = (data.total_score !== undefined ? data.total_score : 0).toFixed(1);
    if (avgEl) avgEl.textContent = (data.average_score !== undefined ? data.average_score : 0).toFixed(1);

    if (!tbody) return;
    tbody.innerHTML = '';

    if (!data.scores || data.scores.length === 0) {
        tbody.innerHTML = `<tr><td colspan="4" class="px-4 py-6 text-center text-slate-400">该学生暂未录入任何科目成绩</td></tr>`;
        return;
    }

    data.scores.forEach((s, index) => {
        let badgeClass = 'bg-emerald-50 text-emerald-700 border-emerald-200';
        let gradeText = '优秀 (≥85)';
        if (s.score < 60) {
            badgeClass = 'bg-red-50 text-red-700 border-red-200';
            gradeText = '不及格 (<60)';
        } else if (s.score < 75) {
            badgeClass = 'bg-slate-50 text-slate-700 border-slate-200';
            gradeText = '及格 (60-74)';
        } else if (s.score < 85) {
            badgeClass = 'bg-blue-50 text-blue-700 border-blue-200';
            gradeText = '良好 (75-84)';
        }

        const tr = document.createElement('tr');
        tr.className = 'hover:bg-slate-50/60 transition';
        tr.innerHTML = `
            <td class="px-4 py-2.5 text-slate-400 font-mono">${index + 1}</td>
            <td class="px-4 py-2.5 font-medium text-slate-800">${s.subject}</td>
            <td class="px-4 py-2.5 font-bold text-slate-900 font-mono">${s.score} 分</td>
            <td class="px-4 py-2.5">
                <span class="inline-flex items-center px-2 py-0.5 rounded text-[11px] font-semibold border ${badgeClass}">
                    ${gradeText}
                </span>
            </td>
        `;
        tbody.appendChild(tr);
    });
}

// 3. 批量录入考试成绩 (对应原代码操作 2)
async function handleSubmitBatchScore(e) {
    if (e) e.preventDefault();
    const subjectInput = document.getElementById('score-subject');
    const textInput = document.getElementById('score-text-content');
    const feedbackBox = document.getElementById('score-feedback-box');

    const subject = subjectInput ? subjectInput.value.trim() : '';
    const text = textInput ? textInput.value.trim() : '';

    if (!subject) {
        showToast('请输入本次考试科目名称', 'warning');
        return;
    }
    if (!text) {
        showToast('请输入或粘贴成绩数据', 'warning');
        return;
    }

    try {
        const res = await fetch('/api/scores/batch-text', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ subject, text })
        });

        const data = await res.json();
        if (!res.ok) {
            throw new Error(data.detail || '成绩录入失败');
        }

        showToast(`录入完成！成功录入/更新 ${data.success_count} 条`, 'success');

        if (feedbackBox) {
            feedbackBox.classList.remove('hidden');
            const hasErrors = data.failed_count > 0;
            feedbackBox.className = `p-3.5 rounded-xl border text-xs ${hasErrors ? 'bg-amber-50 border-amber-200 text-amber-800' : 'bg-emerald-50 border-emerald-200 text-emerald-800'}`;
            feedbackBox.innerHTML = `
                <div class="font-bold flex items-center gap-1.5 mb-1">
                    <i class="fa-solid fa-circle-check"></i> 科目【${data.subject}】成绩录入报告
                </div>
                <div>• 成功录入或更新成绩：<b>${data.success_count}</b> 条</div>
                ${hasErrors ? `
                    <div class="mt-1.5 pt-1.5 border-t border-amber-200">
                        <div class="font-semibold text-red-600 mb-1">未匹配或错误行 (${data.failed_count} 条)：</div>
                        <ul class="list-disc pl-4 space-y-0.5 text-[11px]">
                            ${data.errors.map(err => `<li>${err}</li>`).join('')}
                        </ul>
                    </div>
                ` : ''}
            `;
        }

        if (textInput) textInput.value = '';
        loadAllStudents();
    } catch (err) {
        showToast(err.message, 'error');
    }
}

// 4. 批量添加学生 (对应原代码操作 1)
async function handleSubmitBatchStudent(e) {
    if (e) e.preventDefault();
    const textInput = document.getElementById('student-text-content');
    const feedbackBox = document.getElementById('student-feedback-box');

    const text = textInput ? textInput.value.trim() : '';
    if (!text) {
        showToast('请输入或粘贴学生学号与姓名', 'warning');
        return;
    }

    try {
        const res = await fetch('/api/students/batch-text', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ text })
        });

        const data = await res.json();
        if (!res.ok) {
            throw new Error(data.detail || '学生信息录入失败');
        }

        showToast(`学生录入完成！新增 ${data.added_count} 人，更新 ${data.updated_count} 人`, 'success');

        if (feedbackBox) {
            feedbackBox.classList.remove('hidden');
            const hasErrors = data.errors && data.errors.length > 0;
            feedbackBox.className = `p-3.5 rounded-xl border text-xs bg-emerald-50 border-emerald-200 text-emerald-800`;
            feedbackBox.innerHTML = `
                <div class="font-bold flex items-center gap-1.5 mb-1">
                    <i class="fa-solid fa-circle-check"></i> 学籍信息录入报告
                </div>
                <div>• 新增学生：<b>${data.added_count}</b> 人</div>
                <div>• 更新学生信息：<b>${data.updated_count}</b> 人</div>
                ${hasErrors ? `
                    <div class="mt-1.5 pt-1.5 border-t border-amber-200 text-amber-800">
                        <div class="font-semibold text-red-600 mb-1">提示信息：</div>
                        <ul class="list-disc pl-4 space-y-0.5 text-[11px]">
                            ${data.errors.map(err => `<li>${err}</li>`).join('')}
                        </ul>
                    </div>
                ` : ''}
            `;
        }

        if (textInput) textInput.value = '';
        loadAllStudents();
    } catch (err) {
        showToast(err.message, 'error');
    }
}

// 5. 获取全班学生大表与统计信息
async function loadAllStudents() {
    try {
        const res = await fetch('/api/students');
        if (!res.ok) throw new Error('获取学生列表失败');
        const students = await res.json();

        // 更新顶部汇总统计
        let totalScoreRecords = 0;
        students.forEach(s => totalScoreRecords += s.scores_count);

        const statStudents = document.getElementById('stat-students-count');
        const statScores = document.getElementById('stat-scores-count');
        if (statStudents) statStudents.textContent = students.length;
        if (statScores) statScores.textContent = totalScoreRecords;

        // 渲染大表
        const tbody = document.getElementById('roster-tbody');
        if (!tbody) return;
        tbody.innerHTML = '';

        if (students.length === 0) {
            tbody.innerHTML = `
                <tr>
                    <td colspan="7" class="text-center py-10 text-slate-400">
                        <i class="fa-regular fa-folder-open text-2xl mb-1 text-slate-300 block"></i>
                        目前系统还没有录入任何学生，请先切换到“批量添加学生”录入名单
                    </td>
                </tr>
            `;
            return;
        }

        students.forEach(s => {
            const tr = document.createElement('tr');
            tr.className = 'hover:bg-slate-50/70 transition';

            // 渲染科目细分胶囊标签
            let scoresBadges = '';
            if (s.scores && s.scores.length > 0) {
                scoresBadges = s.scores.map(sc => `
                    <span class="inline-flex items-center gap-1 bg-slate-100 text-slate-700 px-2 py-0.5 rounded text-[11px] font-mono">
                        <span class="text-slate-500 font-sans">${sc.subject}:</span>
                        <strong class="${sc.score < 60 ? 'text-red-600' : 'text-slate-800'}">${sc.score}</strong>
                    </span>
                `).join(' ');
            } else {
                scoresBadges = `<span class="text-slate-400 italic text-[11px]">暂无成绩</span>`;
            }

            tr.innerHTML = `
                <td class="px-4 py-3 font-mono font-semibold text-emerald-700">${s.id}</td>
                <td class="px-4 py-3 font-medium text-slate-800">${s.name}</td>
                <td class="px-4 py-3 text-slate-600 font-mono">${s.scores_count} 门</td>
                <td class="px-4 py-3 max-w-xs flex flex-wrap gap-1">${scoresBadges}</td>
                <td class="px-4 py-3 font-bold text-slate-900 font-mono">${s.total_score}</td>
                <td class="px-4 py-3 font-bold font-mono ${s.average_score < 60 ? 'text-red-500' : 'text-emerald-600'}">${s.average_score.toFixed(1)}</td>
                <td class="px-4 py-3 text-right space-x-2">
                    <button onclick="quickQuery('${s.id}')" class="text-xs text-emerald-600 hover:text-emerald-800 hover:underline font-medium">查成绩</button>
                    <button onclick="deleteStudent(${s.id}, '${s.name}')" class="text-xs text-red-500 hover:text-red-700 hover:underline">删除</button>
                </td>
            `;
            tbody.appendChild(tr);
        });
    } catch (err) {
        console.error('加载全校数据错误:', err);
    }
}

// 快速跳转查分
function quickQuery(studentId) {
    switchTab('query');
    const input = document.getElementById('query-keyword');
    if (input) {
        input.value = studentId;
        handleQueryStudent();
    }
}

// 删除学生
async function deleteStudent(id, name) {
    if (!confirm(`确定要彻底删除学生【${name} (学号: ${id})】吗？\n该操作会同时删除该学生名下的所有成绩数据！`)) {
        return;
    }

    try {
        const res = await fetch(`/api/students/${id}`, { method: 'DELETE' });
        if (!res.ok) {
            const err = await res.json();
            throw new Error(err.detail || '删除失败');
        }
        showToast(`已删除学生【${name}】及其成绩记录`, 'success');
        loadAllStudents();
    } catch (err) {
        showToast(err.message, 'error');
    }
}

// 辅助填充函数
function setSubject(subject) {
    const input = document.getElementById('score-subject');
    if (input) input.value = subject;
}

function fillSampleStudents() {
    const textarea = document.getElementById('student-text-content');
    if (textarea) {
        textarea.value = `101 张三\n102 李四\n103 王五\n104 赵六\n105 钱七`;
    }
}

function fillSampleScores() {
    const subjectInput = document.getElementById('score-subject');
    const textarea = document.getElementById('score-text-content');
    if (subjectInput && !subjectInput.value) {
        subjectInput.value = '高等数学';
    }
    if (textarea) {
        textarea.value = `101 92.5\n李四 88\n103 58\n赵六 96\n105 79.5`;
    }
}

// Toast 提示条管理
function showToast(message, type = 'info') {
    const container = document.getElementById('toast-box');
    if (!container) return;

    const toast = document.createElement('div');
    let bg = 'bg-slate-800 text-white';
    let icon = 'fa-info-circle';

    if (type === 'success') {
        bg = 'bg-emerald-600 text-white';
        icon = 'fa-check-circle';
    } else if (type === 'error') {
        bg = 'bg-red-600 text-white';
        icon = 'fa-circle-xmark';
    } else if (type === 'warning') {
        bg = 'bg-amber-600 text-white';
        icon = 'fa-triangle-exclamation';
    }

    toast.className = `${bg} px-4 py-2.5 rounded-xl shadow-lg text-xs font-semibold flex items-center gap-2 transform transition-all duration-300 translate-y-2 opacity-0 pointer-events-auto`;
    toast.innerHTML = `<i class="fa-solid ${icon}"></i> <span>${message}</span>`;

    container.appendChild(toast);

    // 触发渐入动画
    requestAnimationFrame(() => {
        toast.classList.remove('translate-y-2', 'opacity-0');
    });

    // 3.5秒后自动渐隐并移除
    setTimeout(() => {
        toast.classList.add('opacity-0', '-translate-y-2');
        setTimeout(() => toast.remove(), 300);
    }, 3500);
}

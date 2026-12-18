const DATA_KEY = "campus_forum_demo_data_v1";

function seedData() {
  const examples = [
    ["图书馆三楼还有空位吗？", "准备去自习，想问一下靠窗的插座还能用吗？", ["学习", "图书馆"]],
    ["周五傍晚操场约跑", "六点半在操场北门集合，慢跑三公里，欢迎一起。", ["运动", "活动"]],
    ["食堂二楼的砂锅推荐", "试了番茄汤底，雨天吃刚刚好。饭点人多，建议错峰。", ["校园生活"]],
    ["周末摄影社外拍", "计划从校门口出发去附近公园，手机也可以参加。", ["活动", "摄影"]],
    ["期末复习搭子征集", "想找同学一起复习高数，每周安排两次自习。", ["学习"]],
    ["校园里哪里适合练琴？", "想找一间可以预约的琴房，有同学知道怎么申请吗？", ["校园生活", "音乐"]],
    ["旧教材交换", "有一本用完的大学物理教材，想换一本线性代数习题册。", ["学习", "校园生活"]],
  ];
  return {
    users: [
      { id: 1, username: "campus_demo", nickname: "校园体验员" },
      { id: 2, username: "library_friend", nickname: "图书馆搭子" },
    ],
    posts: examples.map(([title, content, tags], index) => ({
      id: examples.length - index,
      userId: 2,
      title,
      content,
      tags,
      likedBy: index % 2 ? [2] : [],
      created_at: new Date(Date.now() - index * 3600000).toISOString(),
      comments: index === 0 ? [{
        id: 1,
        userId: 2,
        content_text: "东区靠窗还有位置，我刚从那边出来。",
        parent_id: null,
        reply_to_user_id: null,
        likedBy: [],
        created_at: new Date().toISOString(),
      }] : [],
    })),
  };
}

async function digestPassword(username, password) {
  const bytes = new TextEncoder().encode(`${username}\n${password}`);
  const digest = await crypto.subtle.digest("SHA-256", bytes);
  return Array.from(new Uint8Array(digest)).join(".");
}

function nextId(items) {
  return items.reduce((highest, { id }) => Math.max(highest, id), 0) + 1;
}

function loadData() {
  try {
    const saved = JSON.parse(sessionStorage.getItem(DATA_KEY));
    if (Array.isArray(saved?.users) && Array.isArray(saved?.posts)) return saved;
  } catch {
    // 损坏的演示数据可以直接用内置样例恢复。
  }
  return seedData();
}

export function createDemoApi(getSession, ApiError) {
  const data = loadData();
  const save = () => sessionStorage.setItem(DATA_KEY, JSON.stringify(data));
  const getUser = (id) => data.users.find((user) => user.id === id);
  const viewer = () => data.users.find((user) => `demo-${user.id}` === getSession()?.access_token);
  const requireUser = () => {
    const user = viewer();
    if (!user) throw new ApiError(401, "请先登录演示账号。");
    return user;
  };
  const getPost = (id) => {
    const post = data.posts.find((item) => item.id === id);
    if (!post) throw new ApiError(404, "这条帖子不存在。");
    return post;
  };
  const toggleLike = (item, user) => {
    const liked = !item.likedBy.includes(user.id);
    item.likedBy = liked ? [...item.likedBy, user.id] : item.likedBy.filter((id) => id !== user.id);
    save();
    return { liked, likes_count: item.likedBy.length };
  };

  return {
    async register({ username, password, nickname }) {
      if (!crypto.subtle) throw new ApiError(400, "请通过 localhost 打开页面后再注册演示账号。");
      const passwordDigest = await digestPassword(username, password);
      if (data.users.some((user) => user.username === username)) {
        throw new ApiError(400, "这个演示用户名已存在。");
      }
      const id = nextId(data.users);
      data.users.push({ id, username, nickname, passwordDigest });
      save();
      return { user_id: id, message: "注册成功" };
    },
    async login({ username, password }) {
      const user = data.users.find((item) => item.username === username);
      if (!user || user.id === 2) throw new ApiError(400, "用户名或密码不正确。");
      const matches = user.id === 1
        ? password === "demo2026"
        : user.passwordDigest === await digestPassword(username, password);
      if (!matches) throw new ApiError(400, "用户名或密码不正确。");
      return {
        access_token: `demo-${user.id}`,
        token_type: "bearer",
        username: user.username,
        nickname: user.nickname,
      };
    },
    async posts() {
      const viewerId = viewer()?.id;
      return data.posts.map((post) => ({
        id: post.id,
        post_type: "normal",
        author_name: getUser(post.userId)?.nickname,
        title: post.title,
        content: post.content,
        tags: post.tags,
        created_at: post.created_at,
        likes_count: post.likedBy.length,
        has_liked: post.likedBy.includes(viewerId),
        comments_count: post.comments.length,
      }));
    },
    async createPost({ title, content, tags }) {
      const user = requireUser();
      const id = nextId(data.posts);
      data.posts.unshift({
        id, title, content, tags, userId: user.id, likedBy: [], comments: [],
        created_at: new Date().toISOString(),
      });
      save();
      return { post_id: id, message: "发布成功" };
    },
    async likePost(postId) {
      return toggleLike(getPost(postId), requireUser());
    },
    async comments(postId) {
      const viewerId = viewer()?.id;
      const comments = getPost(postId).comments;
      const nodes = new Map(comments.map((comment) => [comment.id, {
        id: comment.id,
        user_id: comment.userId,
        author_name: getUser(comment.userId)?.nickname,
        reply_to_name: getUser(comment.reply_to_user_id)?.nickname,
        content_text: comment.content_text,
        created_at: comment.created_at,
        is_deleted: false,
        likes_count: comment.likedBy.length,
        has_liked: comment.likedBy.includes(viewerId),
        replies: [],
      }]));
      const roots = [];
      for (const comment of comments) {
        const node = nodes.get(comment.id);
        const parent = nodes.get(comment.parent_id);
        if (parent) parent.replies.push(node);
        else roots.push(node);
      }
      return roots;
    },
    async createComment(postId, { content_text, parent_id, reply_to_user_id }) {
      const user = requireUser();
      const post = getPost(postId);
      const id = nextId(data.posts.flatMap((item) => item.comments));
      post.comments.push({
        id, userId: user.id, content_text, parent_id, reply_to_user_id, likedBy: [],
        created_at: new Date().toISOString(),
      });
      save();
      return { comment_id: id, message: "评论成功" };
    },
    async likeComment(commentId) {
      const user = requireUser();
      const comment = data.posts.flatMap((post) => post.comments).find((item) => item.id === commentId);
      if (!comment) throw new ApiError(404, "这条评论不存在。");
      return toggleLike(comment, user);
    },
  };
}

import Foundation

/// 纯 Swift 内存假数据服务（用于 SwiftUI Preview 与离线调试）
@MainActor
final class MockForumService: ForumServiceProtocol {
    private struct MockUser {
        let id: Int
        let username: String
        let password: String
        let nickname: String
        let bio: String?
        let isAdmin: Bool
    }

    private var users: [MockUser]
    private var posts: [Post]
    private var commentsByPostId: [Int: [Comment]]
    private var likedPostIdsByUser: [Int: Set<Int>]
    private var likedCommentIdsByUser: [Int: Set<Int>]
    private var nextUserId: Int
    private var nextPostId: Int
    private var nextCommentId: Int

    init() {
        self.users = [
            MockUser(
                id: 1,
                username: "student01",
                password: "password123",
                nickname: "晨曦同学",
                bio: "计算机学院 2024 级，常驻图书馆三楼。",
                isAdmin: false
            ),
            MockUser(
                id: 2,
                username: "senior02",
                password: "password123",
                nickname: "路人甲",
                bio: "校园百事通",
                isAdmin: false
            ),
            MockUser(
                id: 3,
                username: "admin",
                password: "password123",
                nickname: "校园小助手",
                bio: "社区秩序维护",
                isAdmin: true
            )
        ]

        self.posts = Self.seedPosts()
        self.commentsByPostId = Self.seedComments()
        self.likedPostIdsByUser = [1: [2]]
        self.likedCommentIdsByUser = [1: [11]]
        self.nextUserId = 4
        self.nextPostId = 5
        self.nextCommentId = 20
    }

    func register(_ request: RegisterRequest) async throws -> RegisterResponse {
        try await simulateLatency()

        let username = request.username.trimmingCharacters(in: .whitespacesAndNewlines)
        let nickname = request.nickname.trimmingCharacters(in: .whitespacesAndNewlines)

        guard username.count >= 2 else {
            throw AppError.server(statusCode: 400, message: "用户名至少需要 2 个字符")
        }
        guard request.password.count >= 4 else {
            throw AppError.server(statusCode: 400, message: "密码至少需要 4 位")
        }
        guard !nickname.isEmpty else {
            throw AppError.server(statusCode: 400, message: "请输入昵称")
        }
        if users.contains(where: { $0.username == username }) {
            throw AppError.server(statusCode: 400, message: "用户名已存在")
        }

        let created = MockUser(
            id: nextUserId,
            username: username,
            password: request.password,
            nickname: nickname,
            bio: request.bio,
            isAdmin: false
        )
        users.append(created)
        nextUserId += 1

        return RegisterResponse(message: "注册成功！现在可以去登录了", userId: created.id)
    }

    func login(username: String, password: String) async throws -> LoginResponse {
        try await simulateLatency()

        let trimmed = username.trimmingCharacters(in: .whitespacesAndNewlines)
        guard let user = users.first(where: { $0.username == trimmed && $0.password == password }) else {
            throw AppError.unauthorized("用户名或密码错误（Mock 测试账号：student01 / password123）")
        }

        return LoginResponse(
            accessToken: "mock-token-\(user.username)",
            tokenType: "bearer",
            username: user.username,
            nickname: user.nickname,
            avatar: nil,
            isAdmin: user.isAdmin
        )
    }

    func fetchPosts(token: String?) async throws -> [Post] {
        try await simulateLatency()
        let userId = resolveOptionalUser(token: token)?.id
        let likedSet = userId.flatMap { likedPostIdsByUser[$0] } ?? []

        return posts.map { post in
            var copy = post
            copy.hasLiked = likedSet.contains(post.id)
            return copy
        }
    }

    func createPost(_ request: CreatePostRequest, token: String) async throws -> CreatePostResponse {
        try await simulateLatency()
        let user = try resolveRequiredUser(token: token)

        let title = request.title.trimmingCharacters(in: .whitespacesAndNewlines)
        let content = request.content.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !title.isEmpty, !content.isEmpty else {
            throw AppError.server(statusCode: 400, message: "标题和正文不能为空")
        }

        let newId = nextPostId
        nextPostId += 1

        let newPost = Post(
            id: newId,
            postType: request.postType,
            title: title,
            content: content,
            authorId: user.id,
            authorName: user.nickname,
            authorAvatar: nil,
            authorStatus: "online",
            tags: request.tags,
            imageCount: request.images.count,
            hasImages: !request.images.isEmpty,
            hasLiked: false,
            likesCount: 0,
            commentsCount: 0,
            createdAt: Self.currentTimestampString()
        )
        posts.insert(newPost, at: 0)
        commentsByPostId[newId] = []

        return CreatePostResponse(message: "发布成功", postId: newId)
    }

    func togglePostLike(postId: Int, token: String) async throws -> LikeResponse {
        try await simulateLatency()
        let user = try resolveRequiredUser(token: token)
        guard let index = posts.firstIndex(where: { $0.id == postId }) else {
            throw AppError.server(statusCode: 404, message: "帖子不存在")
        }

        var likedSet = likedPostIdsByUser[user.id] ?? []
        let nowLiked: Bool
        if likedSet.contains(postId) {
            likedSet.remove(postId)
            posts[index].likesCount = max(0, posts[index].likesCount - 1)
            nowLiked = false
        } else {
            likedSet.insert(postId)
            posts[index].likesCount += 1
            nowLiked = true
        }
        likedPostIdsByUser[user.id] = likedSet

        return LikeResponse(liked: nowLiked, likesCount: posts[index].likesCount)
    }

    func fetchComments(postId: Int, token: String?) async throws -> [Comment] {
        try await simulateLatency()
        let userId = resolveOptionalUser(token: token)?.id
        let likedSet = userId.flatMap { likedCommentIdsByUser[$0] } ?? []
        let tree = commentsByPostId[postId] ?? []
        return applyLikedState(to: tree, likedIds: likedSet)
    }

    func createComment(
        postId: Int,
        request: CreateCommentRequest,
        token: String
    ) async throws -> CreateCommentResponse {
        try await simulateLatency()
        let user = try resolveRequiredUser(token: token)
        guard let postIndex = posts.firstIndex(where: { $0.id == postId }) else {
            throw AppError.server(statusCode: 404, message: "帖子不存在")
        }

        let contentText = request.contentText.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !contentText.isEmpty else {
            throw AppError.server(statusCode: 400, message: "评论内容不能为空")
        }

        let replyToName = request.replyToUserId.flatMap { targetId in
            users.first(where: { $0.id == targetId })?.nickname
        }

        let commentId = nextCommentId
        nextCommentId += 1

        let newComment = Comment(
            id: commentId,
            userId: user.id,
            authorName: user.nickname,
            authorAvatar: nil,
            replyToName: replyToName,
            contentText: contentText,
            isDeleted: false,
            likesCount: 0,
            hasLiked: false,
            createdAt: Self.shortTimestampString(),
            replies: []
        )

        var list = commentsByPostId[postId] ?? []
        if let parentId = request.parentId,
           let parentIndex = list.firstIndex(where: { $0.id == parentId }) {
            list[parentIndex].replies.append(newComment)
        } else {
            list.append(newComment)
        }
        commentsByPostId[postId] = list
        posts[postIndex].commentsCount += 1

        return CreateCommentResponse(message: "评论成功", commentId: commentId)
    }

    func toggleCommentLike(commentId: Int, token: String) async throws -> LikeResponse {
        try await simulateLatency()
        let user = try resolveRequiredUser(token: token)
        var likedSet = likedCommentIdsByUser[user.id] ?? []
        let shouldLike = !likedSet.contains(commentId)

        for postId in commentsByPostId.keys {
            guard var tree = commentsByPostId[postId] else { continue }
            if let updatedCount = updateCommentLike(
                in: &tree,
                targetId: commentId,
                increment: shouldLike ? 1 : -1
            ) {
                commentsByPostId[postId] = tree
                if shouldLike {
                    likedSet.insert(commentId)
                } else {
                    likedSet.remove(commentId)
                }
                likedCommentIdsByUser[user.id] = likedSet
                return LikeResponse(liked: shouldLike, likesCount: updatedCount)
            }
        }

        throw AppError.server(statusCode: 404, message: "评论不存在")
    }

    // MARK: - Helpers

    private func simulateLatency() async throws {
        try? await Task.sleep(for: .milliseconds(160))
    }

    private func resolveOptionalUser(token: String?) -> MockUser? {
        guard let token, token.hasPrefix("mock-token-") else { return nil }
        let username = String(token.dropFirst("mock-token-".count))
        return users.first(where: { $0.username == username })
    }

    private func resolveRequiredUser(token: String) throws -> MockUser {
        guard let user = resolveOptionalUser(token: token) else {
            throw AppError.unauthorized("Mock 会话无效，请重新登录")
        }
        return user
    }

    private func applyLikedState(to comments: [Comment], likedIds: Set<Int>) -> [Comment] {
        comments.map { comment in
            var copy = comment
            copy.hasLiked = likedIds.contains(comment.id)
            copy.replies = applyLikedState(to: comment.replies, likedIds: likedIds)
            return copy
        }
    }

    private func updateCommentLike(
        in comments: inout [Comment],
        targetId: Int,
        increment: Int
    ) -> Int? {
        for index in comments.indices {
            if comments[index].id == targetId {
                comments[index].likesCount = max(0, comments[index].likesCount + increment)
                return comments[index].likesCount
            }
            if let nestedCount = updateCommentLike(
                in: &comments[index].replies,
                targetId: targetId,
                increment: increment
            ) {
                return nestedCount
            }
        }
        return nil
    }

    private static func currentTimestampString() -> String {
        let formatter = DateFormatter()
        formatter.dateFormat = "yyyy-MM-dd HH:mm"
        return formatter.string(from: Date())
    }

    private static func shortTimestampString() -> String {
        let formatter = DateFormatter()
        formatter.dateFormat = "MM-dd HH:mm"
        return formatter.string(from: Date())
    }

    private static func seedPosts() -> [Post] {
        [
            Post(
                id: 1,
                postType: "normal",
                title: "图书馆三楼还有空位吗？",
                content: "准备去自习，求问靠窗带插座的位置现在还多吗？刚才路过一楼大厅人还挺多的。",
                authorId: 1,
                authorName: "晨曦同学",
                authorAvatar: nil,
                authorStatus: "online",
                tags: ["学习", "图书馆"],
                imageCount: 0,
                hasImages: false,
                hasLiked: false,
                likesCount: 12,
                commentsCount: 3,
                createdAt: "2026-12-16 14:30"
            ),
            Post(
                id: 2,
                postType: "normal",
                title: "学二食堂新开的牛肉面窗口测评",
                content: "今天中午去尝了一下二楼最里面新开的兰拉，汤底挺香，加面免费，十二点半之后基本不用排队，推荐！",
                authorId: 2,
                authorName: "路人甲",
                authorAvatar: nil,
                authorStatus: "online",
                tags: ["美食", "食堂测评"],
                imageCount: 0,
                hasImages: false,
                hasLiked: true,
                likesCount: 28,
                commentsCount: 1,
                createdAt: "2026-12-16 12:15"
            ),
            Post(
                id: 3,
                postType: "normal",
                title: "出《计算机网络》自顶向下第8版教材（九成新）",
                content: "几乎全新无笔记，附带整理好的期末复习提纲 PDF，校内自提，有意请直接评论联系。",
                authorId: 1,
                authorName: "晨曦同学",
                authorAvatar: nil,
                authorStatus: "online",
                tags: ["二手", "教材"],
                imageCount: 0,
                hasImages: false,
                hasLiked: false,
                likesCount: 5,
                commentsCount: 0,
                createdAt: "2026-12-15 19:40"
            ),
            Post(
                id: 4,
                postType: "normal",
                title: "下周选课系统开放时间提醒",
                content: "教务处刚发了通知，专业选修课下周一上午 10:00 开放第一轮抢课，大家记得提前核对培养方案。",
                authorId: 3,
                authorName: "校园小助手",
                authorAvatar: nil,
                authorStatus: "online",
                tags: ["通知", "选课"],
                imageCount: 0,
                hasImages: false,
                hasLiked: false,
                likesCount: 41,
                commentsCount: 0,
                createdAt: "2026-12-15 09:00"
            )
        ]
    }

    private static func seedComments() -> [Int: [Comment]] {
        [
            1: [
                Comment(
                    id: 10,
                    userId: 2,
                    authorName: "路人甲",
                    authorAvatar: nil,
                    replyToName: nil,
                    contentText: "东区靠窗还有大概五六个位置，插座都是好的。",
                    isDeleted: false,
                    likesCount: 4,
                    hasLiked: false,
                    createdAt: "12-16 14:35",
                    replies: [
                        Comment(
                            id: 11,
                            userId: 1,
                            authorName: "晨曦同学",
                            authorAvatar: nil,
                            replyToName: "路人甲",
                            contentText: "收到，这就过去占个座，感谢！",
                            isDeleted: false,
                            likesCount: 2,
                            hasLiked: true,
                            createdAt: "12-16 14:38",
                            replies: []
                        ),
                        Comment(
                            id: 12,
                            userId: 3,
                            authorName: "校园小助手",
                            authorAvatar: nil,
                            replyToName: "晨曦同学",
                            contentText: "温馨提示：离开超过 30 分钟记得在座位预约系统暂离哦。",
                            isDeleted: false,
                            likesCount: 1,
                            hasLiked: false,
                            createdAt: "12-16 14:42",
                            replies: []
                        )
                    ]
                )
            ],
            2: [
                Comment(
                    id: 13,
                    userId: 1,
                    authorName: "晨曦同学",
                    authorAvatar: nil,
                    replyToName: nil,
                    contentText: "晚饭就去打卡试试！",
                    isDeleted: false,
                    likesCount: 3,
                    hasLiked: false,
                    createdAt: "12-16 12:40",
                    replies: []
                )
            ]
        ]
    }
}

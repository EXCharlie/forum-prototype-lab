import Foundation

/// 树状评论模型 (`GET /api/posts/{post_id}/comments`)
struct Comment: Codable, Identifiable, Hashable, Sendable {
    let id: Int
    let userId: Int
    let authorName: String
    let authorAvatar: String?
    let replyToName: String?
    let contentText: String
    let isDeleted: Bool
    var likesCount: Int
    var hasLiked: Bool
    let createdAt: String
    var replies: [Comment]

    enum CodingKeys: String, CodingKey {
        case id
        case userId = "user_id"
        case authorName = "author_name"
        case authorAvatar = "author_avatar"
        case replyToName = "reply_to_name"
        case contentText = "content_text"
        case isDeleted = "is_deleted"
        case likesCount = "likes_count"
        case hasLiked = "has_liked"
        case createdAt = "created_at"
        case replies
    }
}

/// 发表评论 / 楼中楼回复请求体 (`POST /api/posts/{post_id}/comments`)
struct CreateCommentRequest: Codable, Sendable {
    let contentText: String
    let parentId: Int?
    let replyToUserId: Int?

    enum CodingKeys: String, CodingKey {
        case contentText = "content_text"
        case parentId = "parent_id"
        case replyToUserId = "reply_to_user_id"
    }
}

/// 发表评论响应体 (`POST /api/posts/{post_id}/comments`)
struct CreateCommentResponse: Codable, Sendable {
    let message: String
    let commentId: Int

    enum CodingKeys: String, CodingKey {
        case message
        case commentId = "comment_id"
    }
}

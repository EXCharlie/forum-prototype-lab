import Foundation

/// 帖子列表与详情模型 (`GET /api/posts`)
struct Post: Codable, Identifiable, Hashable, Sendable {
    let id: Int
    let postType: String
    let title: String
    let content: String
    let authorId: Int
    let authorName: String
    let authorAvatar: String?
    let authorStatus: String
    let tags: [String]
    let imageCount: Int
    let hasImages: Bool
    var hasLiked: Bool
    var likesCount: Int
    var commentsCount: Int
    let createdAt: String

    enum CodingKeys: String, CodingKey {
        case id
        case postType = "post_type"
        case title
        case content
        case authorId = "author_id"
        case authorName = "author_name"
        case authorAvatar = "author_avatar"
        case authorStatus = "author_status"
        case tags
        case imageCount = "image_count"
        case hasImages = "has_images"
        case hasLiked = "has_liked"
        case likesCount = "likes_count"
        case commentsCount = "comments_count"
        case createdAt = "created_at"
    }
}

/// 发布新帖请求体 (`POST /api/posts`)
struct CreatePostRequest: Codable, Sendable {
    let postType: String
    let title: String
    let content: String
    let tags: [String]
    let images: [String]

    init(
        postType: String = "normal",
        title: String,
        content: String,
        tags: [String] = [],
        images: [String] = []
    ) {
        self.postType = postType
        self.title = title
        self.content = content
        self.tags = tags
        self.images = images
    }

    enum CodingKeys: String, CodingKey {
        case postType = "post_type"
        case title
        case content
        case tags
        case images
    }
}

/// 发布新帖响应体 (`POST /api/posts`)
struct CreatePostResponse: Codable, Sendable {
    let message: String
    let postId: Int

    enum CodingKeys: String, CodingKey {
        case message
        case postId = "post_id"
    }
}

/// 帖子/评论点赞响应体 (`POST /api/posts/{id}/like` & `POST /api/comments/{id}/like`)
struct LikeResponse: Codable, Sendable {
    let liked: Bool
    let likesCount: Int

    enum CodingKeys: String, CodingKey {
        case liked
        case likesCount = "likes_count"
    }
}

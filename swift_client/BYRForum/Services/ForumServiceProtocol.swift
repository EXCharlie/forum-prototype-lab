import Foundation

/// 校园论坛 MVP 接口协议（对齐 docs/api/API_MVP.md）
protocol ForumServiceProtocol: Sendable {
    func register(_ request: RegisterRequest) async throws -> RegisterResponse
    func login(username: String, password: String) async throws -> LoginResponse
    func fetchPosts(token: String?) async throws -> [Post]
    func createPost(_ request: CreatePostRequest, token: String) async throws -> CreatePostResponse
    func togglePostLike(postId: Int, token: String) async throws -> LikeResponse
    func fetchComments(postId: Int, token: String?) async throws -> [Comment]
    func createComment(postId: Int, request: CreateCommentRequest, token: String) async throws -> CreateCommentResponse
    func toggleCommentLike(commentId: Int, token: String) async throws -> LikeResponse
}

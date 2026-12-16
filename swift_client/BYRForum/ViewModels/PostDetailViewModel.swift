import Foundation
import Observation

/// 楼中楼回复目标信息
struct ReplyTarget: Equatable, Sendable {
    let parentId: Int
    let replyToUserId: Int
    let replyToName: String
}

/// 帖子详情与树状评论状态管理
@Observable
@MainActor
final class PostDetailViewModel {
    var post: Post
    var comments: [Comment] = []
    var isLoadingComments = false
    var isSubmittingComment = false
    var commentText = ""
    var replyTarget: ReplyTarget?
    var errorMessage: String?

    init(post: Post) {
        self.post = post
    }

    func syncPost(_ updated: Post) {
        if updated.id == post.id {
            post = updated
        }
    }

    func loadComments(service: any ForumServiceProtocol, token: String?) async {
        isLoadingComments = true
        errorMessage = nil
        defer { isLoadingComments = false }

        do {
            comments = try await service.fetchComments(postId: post.id, token: token)
        } catch {
            errorMessage = error.localizedDescription
        }
    }

    @discardableResult
    func togglePostLike(
        service: any ForumServiceProtocol,
        authState: AuthState
    ) async -> Post? {
        guard let token = authState.accessToken else { return nil }
        errorMessage = nil

        do {
            let result = try await service.togglePostLike(postId: post.id, token: token)
            post.hasLiked = result.liked
            post.likesCount = result.likesCount
            return post
        } catch {
            authState.handleError(error)
            errorMessage = error.localizedDescription
            return nil
        }
    }

    @discardableResult
    func submitComment(
        service: any ForumServiceProtocol,
        authState: AuthState
    ) async -> Post? {
        guard let token = authState.accessToken else { return nil }
        let trimmed = commentText.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !trimmed.isEmpty else {
            errorMessage = "请输入评论内容"
            return nil
        }

        isSubmittingComment = true
        errorMessage = nil
        defer { isSubmittingComment = false }

        do {
            let request = CreateCommentRequest(
                contentText: trimmed,
                parentId: replyTarget?.parentId,
                replyToUserId: replyTarget?.replyToUserId
            )
            _ = try await service.createComment(postId: post.id, request: request, token: token)
            commentText = ""
            replyTarget = nil
            comments = try await service.fetchComments(postId: post.id, token: token)
            post.commentsCount += 1
            return post
        } catch {
            authState.handleError(error)
            errorMessage = error.localizedDescription
            return nil
        }
    }

    func toggleCommentLike(
        commentId: Int,
        service: any ForumServiceProtocol,
        authState: AuthState
    ) async {
        guard let token = authState.accessToken else { return }
        errorMessage = nil

        do {
            let result = try await service.toggleCommentLike(commentId: commentId, token: token)
            updateCommentLike(in: &comments, targetId: commentId, liked: result.liked, count: result.likesCount)
        } catch {
            authState.handleError(error)
            errorMessage = error.localizedDescription
        }
    }

    private func updateCommentLike(
        in list: inout [Comment],
        targetId: Int,
        liked: Bool,
        count: Int
    ) {
        for index in list.indices {
            if list[index].id == targetId {
                list[index].hasLiked = liked
                list[index].likesCount = count
                return
            }
            if !list[index].replies.isEmpty {
                updateCommentLike(in: &list[index].replies, targetId: targetId, liked: liked, count: count)
            }
        }
    }
}

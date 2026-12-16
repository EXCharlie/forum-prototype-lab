import Foundation
import Observation

/// 帖子列表状态管理（加载、下拉刷新、本地搜索、点赞同步）
@Observable
@MainActor
final class PostListViewModel {
    var posts: [Post] = []
    var searchText = ""
    var isLoading = false
    var errorMessage: String?

    var filteredPosts: [Post] {
        let query = searchText.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !query.isEmpty else { return posts }
        return posts.filter { post in
            post.title.localizedCaseInsensitiveContains(query)
                || post.content.localizedCaseInsensitiveContains(query)
                || post.authorName.localizedCaseInsensitiveContains(query)
                || post.tags.contains(where: { $0.localizedCaseInsensitiveContains(query) })
        }
    }

    func loadPosts(service: any ForumServiceProtocol, token: String?) async {
        isLoading = true
        errorMessage = nil
        defer { isLoading = false }

        do {
            posts = try await service.fetchPosts(token: token)
        } catch {
            errorMessage = error.localizedDescription
        }
    }

    func refresh(service: any ForumServiceProtocol, token: String?) async {
        errorMessage = nil
        do {
            posts = try await service.fetchPosts(token: token)
        } catch {
            errorMessage = error.localizedDescription
        }
    }

    func toggleLike(
        post: Post,
        service: any ForumServiceProtocol,
        authState: AuthState
    ) async {
        guard let token = authState.accessToken else { return }
        errorMessage = nil

        do {
            let result = try await service.togglePostLike(postId: post.id, token: token)
            if let index = posts.firstIndex(where: { $0.id == post.id }) {
                posts[index].hasLiked = result.liked
                posts[index].likesCount = result.likesCount
            }
        } catch {
            authState.handleError(error)
            errorMessage = error.localizedDescription
        }
    }

    func updatePost(_ updated: Post) {
        if let index = posts.firstIndex(where: { $0.id == updated.id }) {
            posts[index] = updated
        }
    }
}

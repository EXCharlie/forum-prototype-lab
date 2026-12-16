import Foundation
import Observation

/// 发布新帖表单状态管理
@Observable
@MainActor
final class CreatePostViewModel {
    var title = ""
    var content = ""
    var tagsText = ""
    var isSubmitting = false
    var errorMessage: String?

    var parsedTags: [String] {
        let separators = CharacterSet(charactersIn: ",，、 ")
        return tagsText
            .components(separatedBy: separators)
            .map { $0.trimmingCharacters(in: .whitespacesAndNewlines) }
            .filter { !$0.isEmpty }
    }

    var canSubmit: Bool {
        !title.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty
            && !content.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty
            && !isSubmitting
    }

    func submit(service: any ForumServiceProtocol, authState: AuthState) async -> Bool {
        guard let token = authState.accessToken else {
            errorMessage = "请先登录后再发帖"
            return false
        }

        let trimmedTitle = title.trimmingCharacters(in: .whitespacesAndNewlines)
        let trimmedContent = content.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !trimmedTitle.isEmpty, !trimmedContent.isEmpty else {
            errorMessage = "标题和正文不能为空"
            return false
        }

        isSubmitting = true
        errorMessage = nil
        defer { isSubmitting = false }

        do {
            let request = CreatePostRequest(
                postType: "normal",
                title: trimmedTitle,
                content: trimmedContent,
                tags: parsedTags,
                images: []
            )
            _ = try await service.createPost(request, token: token)
            return true
        } catch {
            authState.handleError(error)
            errorMessage = error.localizedDescription
            return false
        }
    }
}

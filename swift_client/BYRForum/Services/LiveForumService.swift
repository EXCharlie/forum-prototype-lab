import Foundation

/// 基于 URLSession 的真实后端 API 实现
struct LiveForumService: ForumServiceProtocol {
    let baseURLString: String
    private let session: URLSession

    init(baseURLString: String, session: URLSession = .shared) {
        self.baseURLString = baseURLString
        self.session = session
    }

    func register(_ request: RegisterRequest) async throws -> RegisterResponse {
        let body = try encodeJSON(request)
        return try await performRequest(
            path: "/api/register",
            method: "POST",
            contentType: "application/json",
            body: body,
            token: nil
        )
    }

    func login(username: String, password: String) async throws -> LoginResponse {
        // FastAPI OAuth2PasswordRequestForm 要求 application/x-www-form-urlencoded 表单提交
        let formString = [
            "username=\(Self.formEncode(username))",
            "password=\(Self.formEncode(password))"
        ].joined(separator: "&")

        guard let body = formString.data(using: .utf8) else {
            throw AppError.validation("无法编码登录表单参数")
        }

        return try await performRequest(
            path: "/api/login",
            method: "POST",
            contentType: "application/x-www-form-urlencoded; charset=utf-8",
            body: body,
            token: nil
        )
    }

    func fetchPosts(token: String?) async throws -> [Post] {
        try await performRequest(
            path: "/api/posts",
            method: "GET",
            contentType: nil,
            body: nil,
            token: token
        )
    }

    func createPost(_ request: CreatePostRequest, token: String) async throws -> CreatePostResponse {
        let body = try encodeJSON(request)
        return try await performRequest(
            path: "/api/posts",
            method: "POST",
            contentType: "application/json",
            body: body,
            token: token
        )
    }

    func togglePostLike(postId: Int, token: String) async throws -> LikeResponse {
        try await performRequest(
            path: "/api/posts/\(postId)/like",
            method: "POST",
            contentType: nil,
            body: nil,
            token: token
        )
    }

    func fetchComments(postId: Int, token: String?) async throws -> [Comment] {
        try await performRequest(
            path: "/api/posts/\(postId)/comments",
            method: "GET",
            contentType: nil,
            body: nil,
            token: token
        )
    }

    func createComment(
        postId: Int,
        request: CreateCommentRequest,
        token: String
    ) async throws -> CreateCommentResponse {
        let body = try encodeJSON(request)
        return try await performRequest(
            path: "/api/posts/\(postId)/comments",
            method: "POST",
            contentType: "application/json",
            body: body,
            token: token
        )
    }

    func toggleCommentLike(commentId: Int, token: String) async throws -> LikeResponse {
        try await performRequest(
            path: "/api/comments/\(commentId)/like",
            method: "POST",
            contentType: nil,
            body: nil,
            token: token
        )
    }

    // MARK: - Private Helpers

    private func buildURL(path: String) throws -> URL {
        let trimmed = baseURLString.trimmingCharacters(in: .whitespacesAndNewlines)
        let normalizedBase = trimmed.hasSuffix("/") ? String(trimmed.dropLast()) : trimmed
        guard
            !normalizedBase.isEmpty,
            let baseURL = URL(string: normalizedBase),
            let scheme = baseURL.scheme?.lowercased(),
            scheme == "http" || scheme == "https",
            let finalURL = URL(string: normalizedBase + path)
        else {
            throw AppError.invalidURL(baseURLString)
        }
        return finalURL
    }

    private func encodeJSON<T: Encodable>(_ value: T) throws -> Data {
        do {
            return try JSONEncoder().encode(value)
        } catch {
            throw AppError.decoding("请求体序列化失败：\(error.localizedDescription)")
        }
    }

    private func performRequest<Response: Decodable>(
        path: String,
        method: String,
        contentType: String?,
        body: Data?,
        token: String?
    ) async throws -> Response {
        let url = try buildURL(path: path)
        var request = URLRequest(url: url)
        request.httpMethod = method
        request.timeoutInterval = 15
        request.setValue("application/json", forHTTPHeaderField: "Accept")

        if let contentType {
            request.setValue(contentType, forHTTPHeaderField: "Content-Type")
        }
        if let token, !token.isEmpty {
            request.setValue("Bearer \(token)", forHTTPHeaderField: "Authorization")
        }
        request.httpBody = body

        let data: Data
        let response: URLResponse
        do {
            (data, response) = try await session.data(for: request)
        } catch {
            throw AppError.network(error.localizedDescription)
        }

        guard let httpResponse = response as? HTTPURLResponse else {
            throw AppError.network("未收到有效的 HTTP 响应")
        }

        guard (200...299).contains(httpResponse.statusCode) else {
            let detail = (try? JSONDecoder().decode(APIErrorResponse.self, from: data).detail)
                ?? String(data: data, encoding: .utf8)?.trimmingCharacters(in: .whitespacesAndNewlines)
                ?? "HTTP \(httpResponse.statusCode)"
            if httpResponse.statusCode == 401 {
                throw AppError.unauthorized(detail)
            }
            throw AppError.server(statusCode: httpResponse.statusCode, message: detail)
        }

        do {
            return try JSONDecoder().decode(Response.self, from: data)
        } catch {
            throw AppError.decoding(error.localizedDescription)
        }
    }

    private static func formEncode(_ value: String) -> String {
        var allowed = CharacterSet.alphanumerics
        allowed.insert(charactersIn: "-._~")
        return value.addingPercentEncoding(withAllowedCharacters: allowed) ?? value
    }
}

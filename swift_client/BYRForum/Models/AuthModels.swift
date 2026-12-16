import Foundation

/// 用户注册请求体 (`POST /api/register`)
struct RegisterRequest: Codable, Sendable {
    let username: String
    let password: String
    let nickname: String
    let bio: String?
}

/// 用户注册响应体 (`POST /api/register`)
struct RegisterResponse: Codable, Sendable {
    let message: String
    let userId: Int

    enum CodingKeys: String, CodingKey {
        case message
        case userId = "user_id"
    }
}

/// 用户登录响应体 (`POST /api/login`)
struct LoginResponse: Codable, Sendable {
    let accessToken: String
    let tokenType: String
    let username: String
    let nickname: String
    let avatar: String?
    let isAdmin: Bool

    enum CodingKeys: String, CodingKey {
        case accessToken = "access_token"
        case tokenType = "token_type"
        case username
        case nickname
        case avatar
        case isAdmin = "is_admin"
    }
}

/// 本地持久化与全局登录态会话模型
struct UserSession: Codable, Equatable, Sendable {
    let accessToken: String
    let username: String
    let nickname: String
    let avatar: String?
    let isAdmin: Bool

    init(
        accessToken: String,
        username: String,
        nickname: String,
        avatar: String? = nil,
        isAdmin: Bool = false
    ) {
        self.accessToken = accessToken
        self.username = username
        self.nickname = nickname
        self.avatar = avatar
        self.isAdmin = isAdmin
    }

    init(from loginResponse: LoginResponse) {
        self.accessToken = loginResponse.accessToken
        self.username = loginResponse.username
        self.nickname = loginResponse.nickname
        self.avatar = loginResponse.avatar
        self.isAdmin = loginResponse.isAdmin
    }
}

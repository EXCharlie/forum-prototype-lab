import Foundation
import Observation

/// 全局用户认证状态管理（Token 持久化、登录与登出、401 自动失效清理）
@Observable
@MainActor
final class AuthState {
    private let tokenStore: TokenStore

    private(set) var session: UserSession?

    init(tokenStore: TokenStore? = nil) {
        let resolvedStore = tokenStore ?? TokenStore()
        self.tokenStore = resolvedStore
        self.session = resolvedStore.loadSession()
    }

    var isAuthenticated: Bool {
        session != nil
    }

    var accessToken: String? {
        session?.accessToken
    }

    var displayName: String {
        session?.nickname ?? "未登录"
    }

    func applyLogin(_ response: LoginResponse) {
        let newSession = UserSession(from: response)
        session = newSession
        tokenStore.saveSession(newSession)
    }

    func logout() {
        session = nil
        tokenStore.clearSession()
    }

    /// 若服务端返回 401，自动清理已失效的本地登录态
    func handleError(_ error: Error) {
        if let appError = error as? AppError, appError.isUnauthorized {
            logout()
        }
    }
}

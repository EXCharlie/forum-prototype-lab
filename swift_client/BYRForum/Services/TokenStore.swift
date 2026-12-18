import Foundation

/// 负责本地持久化保存与恢复登录会话（access_token 与基础用户信息）
struct TokenStore: Sendable {
    private let storageKey = "byr_forum_user_session_v1"

    func loadSession() -> UserSession? {
        guard let data = UserDefaults.standard.data(forKey: storageKey) else {
            return nil
        }
        return try? JSONDecoder().decode(UserSession.self, from: data)
    }

    func saveSession(_ session: UserSession) {
        guard let data = try? JSONEncoder().encode(session) else {
            return
        }
        UserDefaults.standard.set(data, forKey: storageKey)
    }

    func clearSession() {
        UserDefaults.standard.removeObject(forKey: storageKey)
    }
}

import Foundation
import Observation

/// 登录与注册页面状态管理
@Observable
@MainActor
final class AuthViewModel {
    var isRegisterMode = false
    var username = ""
    var password = ""
    var nickname = ""
    var bio = ""
    var isLoading = false
    var errorMessage: String?
    var successMessage: String?

    var canSubmit: Bool {
        let trimmedUser = username.trimmingCharacters(in: .whitespacesAndNewlines)
        if trimmedUser.count < 2 || password.count < 4 {
            return false
        }
        if isRegisterMode {
            return !nickname.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty
        }
        return true
    }

    func switchMode(toRegister: Bool) {
        isRegisterMode = toRegister
        errorMessage = nil
        successMessage = nil
    }

    /// 执行登录或注册。登录成功返回 true；注册成功切换回登录模式并返回 false。
    func submit(service: any ForumServiceProtocol, authState: AuthState) async -> Bool {
        errorMessage = nil
        successMessage = nil

        let trimmedUser = username.trimmingCharacters(in: .whitespacesAndNewlines)
        let trimmedNickname = nickname.trimmingCharacters(in: .whitespacesAndNewlines)
        let trimmedBio = bio.trimmingCharacters(in: .whitespacesAndNewlines)

        guard trimmedUser.count >= 2 else {
            errorMessage = "用户名至少需要 2 个字符"
            return false
        }
        guard password.count >= 4 else {
            errorMessage = "密码至少需要 4 位"
            return false
        }
        if isRegisterMode && trimmedNickname.isEmpty {
            errorMessage = "请输入对外展示昵称"
            return false
        }

        isLoading = true
        defer { isLoading = false }

        do {
            if isRegisterMode {
                let request = RegisterRequest(
                    username: trimmedUser,
                    password: password,
                    nickname: trimmedNickname,
                    bio: trimmedBio.isEmpty ? nil : trimmedBio
                )
                let response = try await service.register(request)
                isRegisterMode = false
                successMessage = response.message
                return false
            } else {
                let response = try await service.login(username: trimmedUser, password: password)
                authState.applyLogin(response)
                return true
            }
        } catch {
            errorMessage = error.localizedDescription
            return false
        }
    }
}

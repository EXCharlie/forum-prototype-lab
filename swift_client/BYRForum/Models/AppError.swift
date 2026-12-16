import Foundation

/// 后端统一错误响应结构：`{ "detail": "..." }`
struct APIErrorResponse: Decodable, Sendable {
    let detail: String
}

/// 全局业务与网络错误定义
enum AppError: LocalizedError, Equatable, Sendable {
    case invalidURL(String)
    case network(String)
    case unauthorized(String)
    case server(statusCode: Int, message: String)
    case decoding(String)
    case validation(String)

    var errorDescription: String? {
        switch self {
        case .invalidURL(let url):
            return "无效的服务端地址：\(url)"
        case .network(let message):
            return "网络请求失败：\(message)"
        case .unauthorized(let message):
            return message.isEmpty ? "登录状态已失效，请重新登录" : message
        case .server(_, let message):
            return message.isEmpty ? "服务端返回错误" : message
        case .decoding(let message):
            return "数据解析失败：\(message)"
        case .validation(let message):
            return message
        }
    }

    var isUnauthorized: Bool {
        if case .unauthorized = self {
            return true
        }
        return false
    }
}

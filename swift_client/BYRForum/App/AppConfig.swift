import Foundation
import Observation

/// 数据源模式（支持一键热切换，无需重启或重编译）
enum DataSourceMode: String, CaseIterable, Identifiable, Sendable {
    case mock
    case live

    var id: String { rawValue }

    var title: String {
        switch self {
        case .mock:
            return "Swift 内置 Mock 模式"
        case .live:
            return "本地服务器模式"
        }
    }

    var shortBadge: String {
        switch self {
        case .mock:
            return "Mock 离线演示"
        case .live:
            return "Live 联调"
        }
    }
}

/// 全局应用配置（通过 UserDefaults 持久化，支持界面直接开关切换）
@Observable
@MainActor
final class AppConfig {
    static let defaultServerURL = "http://localhost:8000"

    private enum Keys {
        static let dataSourceMode = "byr_forum_data_source_mode"
        static let serverBaseURL = "byr_forum_server_base_url"
    }

    var dataSourceMode: DataSourceMode {
        didSet {
            UserDefaults.standard.set(dataSourceMode.rawValue, forKey: Keys.dataSourceMode)
        }
    }

    var serverBaseURL: String {
        didSet {
            UserDefaults.standard.set(serverBaseURL, forKey: Keys.serverBaseURL)
        }
    }

    private let mockService = MockForumService()

    init() {
        let savedModeRaw = UserDefaults.standard.string(forKey: Keys.dataSourceMode)
        self.dataSourceMode = savedModeRaw.flatMap(DataSourceMode.init(rawValue:)) ?? .mock

        let savedURL = UserDefaults.standard.string(forKey: Keys.serverBaseURL)
        if let savedURL, !savedURL.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty {
            self.serverBaseURL = savedURL
        } else {
            self.serverBaseURL = Self.defaultServerURL
        }
    }

    /// 实时获取当前生效的服务实例
    var currentService: any ForumServiceProtocol {
        switch dataSourceMode {
        case .mock:
            return mockService
        case .live:
            return LiveForumService(baseURLString: serverBaseURL)
        }
    }

    /// 用于 SwiftUI `.task(id:)` 监听数据源变化并自动刷新
    var serviceKey: String {
        "\(dataSourceMode.rawValue)|\(serverBaseURL)"
    }

    func resetServerURL() {
        serverBaseURL = Self.defaultServerURL
    }
}

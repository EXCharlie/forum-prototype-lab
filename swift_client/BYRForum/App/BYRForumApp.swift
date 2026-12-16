import SwiftUI

/// 应用主入口（注入全局 AppConfig 与 AuthState）
@main
struct BYRForumApp: App {
    @State private var appConfig = AppConfig()
    @State private var authState = AuthState()

    var body: some Scene {
        WindowGroup {
            RootView()
                .environment(appConfig)
                .environment(authState)
        }
        #if os(macOS)
        .defaultSize(width: 1080, height: 720)
        #endif

        #if os(macOS)
        Settings {
            ProfileSettingsView()
                .environment(appConfig)
                .environment(authState)
                .frame(width: 480, height: 440)
        }
        #endif
    }
}

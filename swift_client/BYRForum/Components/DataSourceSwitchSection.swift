import SwiftUI

/// 可复用的数据源切换开关区块（嵌入设置页与登录页底部，切换后即时生效）
struct DataSourceSwitchSection: View {
    @Environment(AppConfig.self) private var appConfig
    @Environment(AuthState.self) private var authState

    var body: some View {
        @Bindable var config = appConfig

        Section {
            Picker("数据源模式", selection: $config.dataSourceMode) {
                ForEach(DataSourceMode.allCases) { mode in
                    Text(mode.title).tag(mode)
                }
            }
            .onChange(of: config.dataSourceMode) { _, _ in
                // 切换 Mock 与真实后端时，避免携带旧模式 Token 造成混淆
                authState.logout()
            }

            if config.dataSourceMode == .live {
                HStack {
                    Text("服务地址")
                    Spacer()
                    TextField("http://localhost:8000", text: $config.serverBaseURL)
                        .multilineTextAlignment(.trailing)
                        .autocorrectionDisabled()
                        #if os(iOS)
                        .textInputAutocapitalization(.never)
                        .keyboardType(.URL)
                        #endif
                }

                if config.serverBaseURL != AppConfig.defaultServerURL {
                    Button("恢复默认地址 (\(AppConfig.defaultServerURL))") {
                        config.resetServerURL()
                    }
                }
            } else {
                LabeledContent("当前状态", value: "纯内存演示数据（无需后端）")
                    .foregroundStyle(.secondary)
            }
        } header: {
            Text("数据源与网络设置")
        } footer: {
            Text("切换模式或修改服务地址后立即生效，无需重启或重新编译。切换数据源会自动退出当前会话。")
        }
    }
}

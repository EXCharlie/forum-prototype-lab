import SwiftUI

/// 个人中心与系统设置页（账号信息、登出与数据源切换）
struct ProfileSettingsView: View {
    @Environment(AppConfig.self) private var appConfig
    @Environment(AuthState.self) private var authState

    @State private var isShowingAuthSheet = false

    var body: some View {
        Form {
            Section("当前账号") {
                if let session = authState.session {
                    HStack(spacing: AppSpacing.md) {
                        AvatarView(name: session.nickname, status: "online", size: 46)
                        VStack(alignment: .leading, spacing: AppSpacing.xs) {
                            HStack(spacing: AppSpacing.xs) {
                                Text(session.nickname)
                                    .font(.headline)
                                if session.isAdmin {
                                    Text("管理员")
                                        .font(AppTypography.tag)
                                        .foregroundStyle(AppColors.tagForeground)
                                        .padding(.horizontal, AppSpacing.sm)
                                        .padding(.vertical, 2)
                                        .background(AppColors.tagBackground, in: Capsule())
                                }
                            }
                            Text("@\(session.username)")
                                .font(AppTypography.meta)
                                .foregroundStyle(.secondary)
                        }
                        Spacer()
                    }
                    .padding(.vertical, AppSpacing.xs)

                    Button("退出登录", role: .destructive) {
                        authState.logout()
                    }
                } else {
                    HStack {
                        VStack(alignment: .leading, spacing: AppSpacing.xs) {
                            Text("未登录")
                                .font(.headline)
                            Text("登录后可发帖、点赞和发表评论")
                                .font(AppTypography.meta)
                                .foregroundStyle(.secondary)
                        }
                        Spacer()
                        Button("登录 / 注册") {
                            isShowingAuthSheet = true
                        }
                        .buttonStyle(.borderedProminent)
                    }
                    .padding(.vertical, AppSpacing.xs)
                }
            }

            DataSourceSwitchSection()

            Section("关于应用") {
                LabeledContent("当前数据源", value: appConfig.dataSourceMode.shortBadge)
                LabeledContent("客户端版本", value: "MVP 1.0")
            }
        }
        .formStyle(.grouped)
        .navigationTitle("我的与设置")
        .sheet(isPresented: $isShowingAuthSheet) {
            AuthView()
        }
    }
}

import SwiftUI

/// 登录与注册页面（底部集成数据源切换开关）
struct AuthView: View {
    @Environment(AppConfig.self) private var appConfig
    @Environment(AuthState.self) private var authState
    @Environment(\.dismiss) private var dismiss

    var isPresentedModally: Bool = true
    @State private var viewModel = AuthViewModel()

    var body: some View {
        NavigationStack {
            Form {
                Section {
                    Picker("操作类型", selection: Binding(
                        get: { viewModel.isRegisterMode },
                        set: { viewModel.switchMode(toRegister: $0) }
                    )) {
                        Text("登录").tag(false)
                        Text("注册").tag(true)
                    }
                    .pickerStyle(.segmented)
                }

                if let errorMessage = viewModel.errorMessage {
                    Section {
                        ErrorBannerView(message: errorMessage) {
                            viewModel.errorMessage = nil
                        }
                        .listRowInsets(EdgeInsets())
                        .listRowBackground(Color.clear)
                    }
                }

                if let successMessage = viewModel.successMessage {
                    Section {
                        ErrorBannerView(message: successMessage, isSuccess: true) {
                            viewModel.successMessage = nil
                        }
                        .listRowInsets(EdgeInsets())
                        .listRowBackground(Color.clear)
                    }
                }

                Section {
                    TextField("用户名（至少 2 个字符）", text: $viewModel.username)
                        .autocorrectionDisabled()
                        #if os(iOS)
                        .textInputAutocapitalization(.never)
                        .textContentType(.username)
                        #endif

                    SecureField("密码（至少 4 位）", text: $viewModel.password)
                        #if os(iOS)
                        .textContentType(viewModel.isRegisterMode ? .newPassword : .password)
                        #endif

                    if viewModel.isRegisterMode {
                        TextField("昵称（对外展示）", text: $viewModel.nickname)
                        TextField("个人简介（选填）", text: $viewModel.bio)
                    }
                } header: {
                    Text(viewModel.isRegisterMode ? "注册新账号" : "账号密码登录")
                } footer: {
                    if appConfig.dataSourceMode == .mock && !viewModel.isRegisterMode {
                        Text("Mock 模式测试账号：student01 / password123")
                    }
                }

                Section {
                    Button {
                        Task {
                            let loggedIn = await viewModel.submit(
                                service: appConfig.currentService,
                                authState: authState
                            )
                            if loggedIn && isPresentedModally {
                                dismiss()
                            }
                        }
                    } label: {
                        HStack {
                            Spacer()
                            if viewModel.isLoading {
                                ProgressView()
                                    .padding(.trailing, AppSpacing.xs)
                            }
                            Text(viewModel.isRegisterMode ? "注册账号" : "登录")
                                .fontWeight(.semibold)
                            Spacer()
                        }
                    }
                    .disabled(!viewModel.canSubmit || viewModel.isLoading)

                    if appConfig.dataSourceMode == .mock && !viewModel.isRegisterMode {
                        Button("一键填入 Mock 测试账号") {
                            viewModel.username = "student01"
                            viewModel.password = "password123"
                        }
                    }
                }

                DataSourceSwitchSection()
            }
            .formStyle(.grouped)
            .navigationTitle(viewModel.isRegisterMode ? "注册" : "登录校园论坛")
            #if os(iOS)
            .navigationBarTitleDisplayMode(.inline)
            #endif
            .toolbar {
                if isPresentedModally {
                    ToolbarItem(placement: .cancellationAction) {
                        Button("关闭") {
                            dismiss()
                        }
                    }
                }
            }
        }
        #if os(macOS)
        .frame(minWidth: 440, minHeight: 500)
        #endif
    }
}

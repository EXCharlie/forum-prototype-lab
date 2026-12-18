import SwiftUI

/// 发布新帖表单 Sheet
struct CreatePostView: View {
    @Environment(AppConfig.self) private var appConfig
    @Environment(AuthState.self) private var authState
    @Environment(\.dismiss) private var dismiss

    @State private var viewModel = CreatePostViewModel()
    let onCreated: () -> Void

    var body: some View {
        NavigationStack {
            Form {
                if let errorMessage = viewModel.errorMessage {
                    Section {
                        ErrorBannerView(message: errorMessage) {
                            viewModel.errorMessage = nil
                        }
                        .listRowInsets(EdgeInsets())
                        .listRowBackground(Color.clear)
                    }
                }

                Section("标题与标签") {
                    TextField("请输入帖子标题", text: $viewModel.title)
                    TextField("标签（用逗号或空格分隔，如：学习, 图书馆）", text: $viewModel.tagsText)
                        #if os(iOS)
                        .textInputAutocapitalization(.never)
                        #endif

                    if !viewModel.parsedTags.isEmpty {
                        TagListView(tags: viewModel.parsedTags)
                    }
                }

                Section("正文内容") {
                    TextEditor(text: $viewModel.content)
                        .frame(minHeight: 160)
                }
            }
            .formStyle(.grouped)
            .navigationTitle("发布新帖")
            #if os(iOS)
            .navigationBarTitleDisplayMode(.inline)
            #endif
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button("取消") {
                        dismiss()
                    }
                    .disabled(viewModel.isSubmitting)
                }

                ToolbarItem(placement: .confirmationAction) {
                    Button {
                        Task {
                            let success = await viewModel.submit(
                                service: appConfig.currentService,
                                authState: authState
                            )
                            if success {
                                onCreated()
                                dismiss()
                            }
                        }
                    } label: {
                        if viewModel.isSubmitting {
                            ProgressView()
                        } else {
                            Text("发布")
                        }
                    }
                    .disabled(!viewModel.canSubmit)
                }
            }
        }
        #if os(macOS)
        .frame(minWidth: 480, minHeight: 440)
        #endif
    }
}

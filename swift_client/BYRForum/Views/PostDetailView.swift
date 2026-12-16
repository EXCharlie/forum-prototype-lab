import SwiftUI

/// 帖子详情与树状评论页（支持评论、楼中楼回复、点赞）
struct PostDetailView: View {
    @Environment(AppConfig.self) private var appConfig
    @Environment(AuthState.self) private var authState

    @State private var viewModel: PostDetailViewModel
    @FocusState private var isComposerFocused: Bool
    let onPostUpdated: (Post) -> Void
    let onRequireAuth: () -> Void

    init(
        post: Post,
        onPostUpdated: @escaping (Post) -> Void,
        onRequireAuth: @escaping () -> Void
    ) {
        _viewModel = State(initialValue: PostDetailViewModel(post: post))
        self.onPostUpdated = onPostUpdated
        self.onRequireAuth = onRequireAuth
    }

    var body: some View {
        List {
            Section {
                postHeaderContent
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

            Section {
                if viewModel.isLoadingComments && viewModel.comments.isEmpty {
                    HStack {
                        Spacer()
                        ProgressView("加载评论中...")
                        Spacer()
                    }
                    .padding(.vertical, AppSpacing.md)
                } else if viewModel.comments.isEmpty {
                    Text("暂无评论，快来抢沙发吧")
                        .font(AppTypography.postBody)
                        .foregroundStyle(.secondary)
                        .padding(.vertical, AppSpacing.sm)
                } else {
                    ForEach(viewModel.comments) { comment in
                        CommentRowView(
                            comment: comment,
                            onReply: { target in
                                guard authState.isAuthenticated else {
                                    onRequireAuth()
                                    return
                                }
                                viewModel.replyTarget = target
                                isComposerFocused = true
                            },
                            onToggleLike: { commentId in
                                guard authState.isAuthenticated else {
                                    onRequireAuth()
                                    return
                                }
                                Task {
                                    await viewModel.toggleCommentLike(
                                        commentId: commentId,
                                        service: appConfig.currentService,
                                        authState: authState
                                    )
                                }
                            }
                        )
                    }
                }
            } header: {
                Text("全部评论 (\(viewModel.post.commentsCount))")
            }
        }
        .navigationTitle("帖子详情")
        #if os(iOS)
        .navigationBarTitleDisplayMode(.inline)
        #endif
        .refreshable {
            await viewModel.loadComments(
                service: appConfig.currentService,
                token: authState.accessToken
            )
        }
        .safeAreaInset(edge: .bottom) {
            commentComposerBar
        }
        .task(id: "\(viewModel.post.id)|\(appConfig.serviceKey)|\(authState.isAuthenticated)") {
            await viewModel.loadComments(
                service: appConfig.currentService,
                token: authState.accessToken
            )
        }
    }

    private var postHeaderContent: some View {
        VStack(alignment: .leading, spacing: AppSpacing.md) {
            HStack(spacing: AppSpacing.sm) {
                AvatarView(
                    name: viewModel.post.authorName,
                    status: viewModel.post.authorStatus,
                    size: 40
                )
                VStack(alignment: .leading, spacing: 2) {
                    Text(viewModel.post.authorName)
                        .font(.headline)
                    Text(viewModel.post.createdAt)
                        .font(AppTypography.meta)
                        .foregroundStyle(.secondary)
                }
                Spacer()
            }

            Text(viewModel.post.title)
                .font(AppTypography.detailTitle)
                .foregroundStyle(.primary)
                .textSelection(.enabled)

            Text(viewModel.post.content)
                .font(AppTypography.postBody)
                .foregroundStyle(.primary)
                .textSelection(.enabled)
                .fixedSize(horizontal: false, vertical: true)

            TagListView(tags: viewModel.post.tags)

            HStack(spacing: AppSpacing.md) {
                LikeButton(
                    isLiked: viewModel.post.hasLiked,
                    count: viewModel.post.likesCount
                ) {
                    guard authState.isAuthenticated else {
                        onRequireAuth()
                        return
                    }
                    Task {
                        if let updated = await viewModel.togglePostLike(
                            service: appConfig.currentService,
                            authState: authState
                        ) {
                            onPostUpdated(updated)
                        }
                    }
                }

                HStack(spacing: AppSpacing.xs) {
                    Image(systemName: "bubble.right")
                    Text("\(viewModel.post.commentsCount) 条评论")
                        .monospacedDigit()
                }
                .font(AppTypography.meta)
                .foregroundStyle(.secondary)

                Spacer()
            }
        }
        .padding(.vertical, AppSpacing.xs)
    }

    private var commentComposerBar: some View {
        VStack(spacing: AppSpacing.xs) {
            Divider()

            if let target = viewModel.replyTarget {
                HStack(spacing: AppSpacing.xs) {
                    Text("正在回复 @\(target.replyToName)")
                        .font(AppTypography.meta)
                        .foregroundStyle(AppColors.accent)
                    Spacer()
                    Button {
                        viewModel.replyTarget = nil
                    } label: {
                        Image(systemName: "xmark.circle.fill")
                            .foregroundStyle(.secondary)
                    }
                    .buttonStyle(.plain)
                    .accessibilityLabel("取消回复")
                }
                .padding(.horizontal, AppSpacing.lg)
                .padding(.top, AppSpacing.xs)
            }

            if authState.isAuthenticated {
                HStack(spacing: AppSpacing.sm) {
                    TextField(
                        viewModel.replyTarget == nil ? "写下你的评论..." : "输入回复内容...",
                        text: $viewModel.commentText,
                        axis: .vertical
                    )
                    .textFieldStyle(.roundedBorder)
                    .lineLimit(1...4)
                    .focused($isComposerFocused)

                    Button {
                        Task {
                            if let updated = await viewModel.submitComment(
                                service: appConfig.currentService,
                                authState: authState
                            ) {
                                onPostUpdated(updated)
                                isComposerFocused = false
                            }
                        }
                    } label: {
                        if viewModel.isSubmittingComment {
                            ProgressView()
                                .frame(width: 28, height: 28)
                        } else {
                            Image(systemName: "paperplane.fill")
                                .font(.body.weight(.semibold))
                        }
                    }
                    .buttonStyle(.borderedProminent)
                    .disabled(
                        viewModel.commentText.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty
                            || viewModel.isSubmittingComment
                    )
                }
                .padding(.horizontal, AppSpacing.lg)
                .padding(.vertical, AppSpacing.sm)
            } else {
                HStack {
                    Text("登录后即可发表评论与点赞")
                        .font(AppTypography.meta)
                        .foregroundStyle(.secondary)
                    Spacer()
                    Button("登录 / 注册", action: onRequireAuth)
                        .buttonStyle(.borderedProminent)
                        .controlSize(.small)
                }
                .padding(.horizontal, AppSpacing.lg)
                .padding(.vertical, AppSpacing.sm)
            }
        }
        .background(.bar)
    }
}

import SwiftUI

/// 帖子列表页（支持下拉刷新、搜索过滤、发帖与点赞）
struct PostListView: View {
    @Environment(AppConfig.self) private var appConfig
    @Environment(AuthState.self) private var authState

    @Bindable var viewModel: PostListViewModel
    var selectedPostId: Binding<Int?>?
    var onRequireAuth: () -> Void
    var onTapCreatePost: () -> Void

    var body: some View {
        Group {
            if viewModel.isLoading && viewModel.posts.isEmpty {
                ProgressView("正在加载帖子...")
                    .frame(maxWidth: .infinity, maxHeight: .infinity)
            } else if let errorMessage = viewModel.errorMessage, viewModel.posts.isEmpty {
                ForumEmptyStateView(
                    title: "加载失败",
                    systemImage: "wifi.exclamationmark",
                    description: errorMessage,
                    retryTitle: "重试"
                ) {
                    Task {
                        await viewModel.loadPosts(
                            service: appConfig.currentService,
                            token: authState.accessToken
                        )
                    }
                }
            } else if viewModel.filteredPosts.isEmpty {
                ForumEmptyStateView(
                    title: viewModel.searchText.isEmpty ? "暂无帖子" : "未找到匹配帖子",
                    systemImage: viewModel.searchText.isEmpty ? "bubble.left.and.bubble.right" : "magnifyingglass",
                    description: viewModel.searchText.isEmpty ? "成为第一个发帖的人吧" : "请尝试更换搜索关键词"
                )
            } else {
                listContent
            }
        }
        .navigationTitle("校园广场")
        .searchable(text: $viewModel.searchText, prompt: "搜索标题、正文、作者或标签")
        .refreshable {
            await viewModel.refresh(
                service: appConfig.currentService,
                token: authState.accessToken
            )
        }
        .toolbar {
            ToolbarItem(placement: .primaryAction) {
                Button {
                    if authState.isAuthenticated {
                        onTapCreatePost()
                    } else {
                        onRequireAuth()
                    }
                } label: {
                    Label("发帖", systemImage: "square.and.pencil")
                }
            }

            #if os(macOS)
            ToolbarItem(placement: .automatic) {
                Button {
                    Task {
                        await viewModel.refresh(
                            service: appConfig.currentService,
                            token: authState.accessToken
                        )
                    }
                } label: {
                    Label("刷新", systemImage: "arrow.clockwise")
                }
            }
            #endif
        }
        .safeAreaInset(edge: .top) {
            if let errorMessage = viewModel.errorMessage, !viewModel.posts.isEmpty {
                ErrorBannerView(message: errorMessage) {
                    viewModel.errorMessage = nil
                }
                .padding(.horizontal, AppSpacing.lg)
                .padding(.top, AppSpacing.xs)
            }
        }
        .task(id: "\(appConfig.serviceKey)|\(authState.isAuthenticated)") {
            await viewModel.loadPosts(
                service: appConfig.currentService,
                token: authState.accessToken
            )
        }
    }

    @ViewBuilder
    private var listContent: some View {
        if let selectedPostId {
            List(viewModel.filteredPosts, selection: selectedPostId) { post in
                PostCardView(post: post) {
                    handleLikeTap(post: post)
                }
                .tag(post.id)
            }
        } else {
            List(viewModel.filteredPosts) { post in
                NavigationLink(value: post.id) {
                    PostCardView(post: post) {
                        handleLikeTap(post: post)
                    }
                }
            }
        }
    }

    private func handleLikeTap(post: Post) {
        guard authState.isAuthenticated else {
            onRequireAuth()
            return
        }
        Task {
            await viewModel.toggleLike(
                post: post,
                service: appConfig.currentService,
                authState: authState
            )
        }
    }
}

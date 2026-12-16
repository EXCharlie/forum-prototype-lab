#if os(macOS)
import SwiftUI

/// macOS 专属主容器：采用原生三栏 NavigationSplitView 与 macOS 快捷键交互
struct macOSRootView: View {
    @Environment(AppConfig.self) private var appConfig
    @Environment(AuthState.self) private var authState

    @State private var postListViewModel = PostListViewModel()
    @State private var selectedSidebar: SidebarItem? = .feed
    @State private var selectedPostId: Int?
    @State private var isShowingAuthSheet = false
    @State private var isShowingCreatePostSheet = false

    private enum SidebarItem: String, CaseIterable, Identifiable, Hashable {
        case feed = "校园广场"
        case settings = "我的与设置"

        var id: String { rawValue }

        var systemImage: String {
            switch self {
            case .feed:
                return "bubble.left.and.bubble.right"
            case .settings:
                return "person.crop.circle"
            }
        }
    }

    var body: some View {
        NavigationSplitView {
            List(SidebarItem.allCases, selection: $selectedSidebar) { item in
                Label(item.rawValue, systemImage: item.systemImage)
                    .tag(item)
            }
            .navigationSplitViewColumnWidth(min: 170, ideal: 200, max: 240)
            .safeAreaInset(edge: .bottom) {
                sidebarStatusFooter
            }
        } content: {
            switch selectedSidebar ?? .feed {
            case .feed:
                PostListView(
                    viewModel: postListViewModel,
                    selectedPostId: $selectedPostId,
                    onRequireAuth: { isShowingAuthSheet = true },
                    onTapCreatePost: { isShowingCreatePostSheet = true }
                )
                .navigationSplitViewColumnWidth(min: 300, ideal: 360, max: 460)
            case .settings:
                ProfileSettingsView()
                    .navigationSplitViewColumnWidth(min: 340, ideal: 420, max: 520)
            }
        } detail: {
            if (selectedSidebar ?? .feed) == .feed,
               let postId = selectedPostId,
               let post = postListViewModel.posts.first(where: { $0.id == postId }) {
                PostDetailView(
                    post: post,
                    onPostUpdated: { updated in
                        postListViewModel.updatePost(updated)
                    },
                    onRequireAuth: { isShowingAuthSheet = true }
                )
                .id(post.id)
            } else {
                ForumEmptyStateView(
                    title: (selectedSidebar ?? .feed) == .settings ? "设置与账号" : "选择一个帖子",
                    systemImage: (selectedSidebar ?? .feed) == .settings ? "gearshape" : "doc.text",
                    description: (selectedSidebar ?? .feed) == .settings
                        ? "可在中间栏管理账号登录、切换 Mock/本地服务器数据源，或按 ⌘, 打开系统设置窗口"
                        : "从列表选择帖子查看详情与楼中楼评论（快捷键：⌘N 发帖，⌘R 刷新）"
                )
            }
        }
        .background {
            // macOS 全局键盘快捷键支持
            Group {
                Button("") {
                    if authState.isAuthenticated {
                        isShowingCreatePostSheet = true
                    } else {
                        isShowingAuthSheet = true
                    }
                }
                .keyboardShortcut("n", modifiers: .command)

                Button("") {
                    Task {
                        await postListViewModel.refresh(
                            service: appConfig.currentService,
                            token: authState.accessToken
                        )
                    }
                }
                .keyboardShortcut("r", modifiers: .command)
            }
            .hidden()
        }
        .sheet(isPresented: $isShowingAuthSheet) {
            AuthView()
        }
        .sheet(isPresented: $isShowingCreatePostSheet) {
            CreatePostView {
                Task {
                    await postListViewModel.refresh(
                        service: appConfig.currentService,
                        token: authState.accessToken
                    )
                }
            }
        }
    }

    private var sidebarStatusFooter: some View {
        VStack(alignment: .leading, spacing: AppSpacing.xs) {
            Divider()
            HStack(spacing: AppSpacing.xs) {
                Circle()
                    .fill(appConfig.dataSourceMode == .mock ? Color.orange : Color.green)
                    .frame(width: 8, height: 8)
                Text(appConfig.dataSourceMode.shortBadge)
                    .font(AppTypography.meta)
                    .foregroundStyle(.secondary)
            }
            Text(authState.isAuthenticated ? "已登录：\(authState.displayName)" : "未登录")
                .font(AppTypography.meta)
                .foregroundStyle(.secondary)
                .lineLimit(1)
        }
        .padding(.horizontal, AppSpacing.md)
        .padding(.vertical, AppSpacing.sm)
    }
}
#endif

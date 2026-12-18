import SwiftUI

/// iPadOS 专属主容器：采用原生三栏 NavigationSplitView
struct iPadOSRootView: View {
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
            .navigationTitle("校园论坛")
        } content: {
            switch selectedSidebar ?? .feed {
            case .feed:
                PostListView(
                    viewModel: postListViewModel,
                    selectedPostId: $selectedPostId,
                    onRequireAuth: { isShowingAuthSheet = true },
                    onTapCreatePost: { isShowingCreatePostSheet = true }
                )
            case .settings:
                ProfileSettingsView()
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
                        ? "在中间栏切换数据源模式、修改服务地址或管理登录状态"
                        : "从列表中选择一篇帖子查看正文和树状评论"
                )
            }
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
}

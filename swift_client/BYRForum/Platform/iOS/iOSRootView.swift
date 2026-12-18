#if os(iOS)
import SwiftUI

/// iPhone 专属主容器：采用原生 TabView + NavigationStack
struct iOSRootView: View {
    @Environment(AppConfig.self) private var appConfig
    @Environment(AuthState.self) private var authState

    @State private var postListViewModel = PostListViewModel()
    @State private var selectedTab: Tab = .feed
    @State private var isShowingAuthSheet = false
    @State private var isShowingCreatePostSheet = false

    private enum Tab: Hashable {
        case feed
        case profile
    }

    var body: some View {
        TabView(selection: $selectedTab) {
            NavigationStack {
                PostListView(
                    viewModel: postListViewModel,
                    selectedPostId: nil,
                    onRequireAuth: { isShowingAuthSheet = true },
                    onTapCreatePost: { isShowingCreatePostSheet = true }
                )
                .navigationDestination(for: Int.self) { postId in
                    if let post = postListViewModel.posts.first(where: { $0.id == postId }) {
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
                            title: "帖子不存在",
                            systemImage: "doc.questionmark",
                            description: "该帖子可能已被刷新移除"
                        )
                    }
                }
            }
            .tabItem {
                Label("广场", systemImage: "bubble.left.and.bubble.right")
            }
            .tag(Tab.feed)

            NavigationStack {
                ProfileSettingsView()
            }
            .tabItem {
                Label("我的与设置", systemImage: "person.crop.circle")
            }
            .tag(Tab.profile)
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
#endif

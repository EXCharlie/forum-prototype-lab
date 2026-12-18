import SwiftUI

/// 帖子列表卡片组件
struct PostCardView: View {
    let post: Post
    let onLikeTap: () -> Void

    var body: some View {
        VStack(alignment: .leading, spacing: AppSpacing.sm) {
            HStack(spacing: AppSpacing.sm) {
                AvatarView(name: post.authorName, status: post.authorStatus, size: 32)
                VStack(alignment: .leading, spacing: 2) {
                    Text(post.authorName)
                        .font(.subheadline.weight(.medium))
                        .foregroundStyle(.primary)
                    Text(post.createdAt)
                        .font(AppTypography.meta)
                        .foregroundStyle(.secondary)
                }
                Spacer()
            }

            Text(post.title)
                .font(AppTypography.postTitle)
                .foregroundStyle(.primary)
                .lineLimit(2)

            Text(post.content)
                .font(AppTypography.postBody)
                .foregroundStyle(.secondary)
                .lineLimit(3)

            TagListView(tags: post.tags)

            HStack(spacing: AppSpacing.md) {
                LikeButton(
                    isLiked: post.hasLiked,
                    count: post.likesCount,
                    action: onLikeTap
                )

                HStack(spacing: AppSpacing.xs) {
                    Image(systemName: "bubble.right")
                    Text("\(post.commentsCount)")
                        .monospacedDigit()
                }
                .font(AppTypography.meta)
                .foregroundStyle(.secondary)

                Spacer()
            }
        }
        .padding(.vertical, AppSpacing.xs)
    }
}

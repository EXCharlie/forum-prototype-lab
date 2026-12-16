import SwiftUI

/// 通用点赞按钮（复用于帖子卡片、帖子详情、评论与楼中楼）
struct LikeButton: View {
    let isLiked: Bool
    let count: Int
    let action: () -> Void

    var body: some View {
        Button(action: action) {
            HStack(spacing: AppSpacing.xs) {
                Image(systemName: isLiked ? "heart.fill" : "heart")
                    .symbolEffect(.bounce, value: isLiked)
                Text("\(count)")
                    .monospacedDigit()
            }
            .font(AppTypography.meta)
            .foregroundStyle(isLiked ? AppColors.likeActive : AppColors.likeInactive)
            .padding(.vertical, AppSpacing.xs)
            .padding(.horizontal, AppSpacing.sm)
            .background(
                (isLiked ? AppColors.likeActive.opacity(0.12) : Color.secondary.opacity(0.08)),
                in: Capsule()
            )
        }
        .buttonStyle(.plain)
        .accessibilityLabel(isLiked ? "取消点赞，当前 \(count) 个赞" : "点赞，当前 \(count) 个赞")
    }
}

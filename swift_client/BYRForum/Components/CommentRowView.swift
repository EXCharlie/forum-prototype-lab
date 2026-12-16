import SwiftUI

/// 树状评论行组件（支持一级评论、楼中楼缩进回复、已删除占位与评论点赞）
struct CommentRowView: View {
    let comment: Comment
    let rootParentId: Int
    let isReply: Bool
    let onReply: (ReplyTarget) -> Void
    let onToggleLike: (Int) -> Void

    init(
        comment: Comment,
        rootParentId: Int? = nil,
        isReply: Bool = false,
        onReply: @escaping (ReplyTarget) -> Void,
        onToggleLike: @escaping (Int) -> Void
    ) {
        self.comment = comment
        self.rootParentId = rootParentId ?? comment.id
        self.isReply = isReply
        self.onReply = onReply
        self.onToggleLike = onToggleLike
    }

    var body: some View {
        VStack(alignment: .leading, spacing: AppSpacing.sm) {
            HStack(alignment: .top, spacing: AppSpacing.sm) {
                AvatarView(name: comment.authorName, size: isReply ? 26 : 32)

                VStack(alignment: .leading, spacing: AppSpacing.xs) {
                    HStack(spacing: AppSpacing.xs) {
                        Text(comment.authorName)
                            .font(.subheadline.weight(.medium))
                        if let replyToName = comment.replyToName, !replyToName.isEmpty {
                            Text("回复 @\(replyToName)")
                                .font(AppTypography.meta)
                                .foregroundStyle(.secondary)
                        }
                        Spacer()
                        Text(comment.createdAt)
                            .font(AppTypography.meta)
                            .foregroundStyle(.secondary)
                    }

                    if comment.isDeleted {
                        Text("该评论已删除")
                            .font(AppTypography.postBody)
                            .italic()
                            .foregroundStyle(.secondary)
                    } else {
                        Text(comment.contentText)
                            .font(AppTypography.postBody)
                            .foregroundStyle(.primary)
                            .fixedSize(horizontal: false, vertical: true)
                    }

                    if !comment.isDeleted {
                        HStack(spacing: AppSpacing.md) {
                            LikeButton(
                                isLiked: comment.hasLiked,
                                count: comment.likesCount,
                                action: { onToggleLike(comment.id) }
                            )

                            Button {
                                onReply(
                                    ReplyTarget(
                                        parentId: rootParentId,
                                        replyToUserId: comment.userId,
                                        replyToName: comment.authorName
                                    )
                                )
                            } label: {
                                Label("回复", systemImage: "arrowshape.turn.up.left")
                                    .font(AppTypography.meta)
                                    .foregroundStyle(.secondary)
                            }
                            .buttonStyle(.plain)
                        }
                        .padding(.top, 2)
                    }
                }
            }

            if !comment.replies.isEmpty {
                VStack(alignment: .leading, spacing: AppSpacing.sm) {
                    ForEach(comment.replies) { reply in
                        CommentRowView(
                            comment: reply,
                            rootParentId: rootParentId,
                            isReply: true,
                            onReply: onReply,
                            onToggleLike: onToggleLike
                        )
                    }
                }
                .padding(.leading, AppSpacing.lg)
                .padding(.top, AppSpacing.xs)
                .overlay(alignment: .leading) {
                    Rectangle()
                        .fill(AppColors.divider)
                        .frame(width: 2)
                        .padding(.leading, AppSpacing.sm)
                }
            }
        }
        .padding(.vertical, AppSpacing.xs)
    }
}

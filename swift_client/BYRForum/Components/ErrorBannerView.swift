import SwiftUI

/// 统一内联错误/成功横幅提示
struct ErrorBannerView: View {
    let message: String
    var isSuccess: Bool = false
    var onDismiss: (() -> Void)?

    var body: some View {
        HStack(spacing: AppSpacing.sm) {
            Image(systemName: isSuccess ? "checkmark.circle.fill" : "exclamationmark.triangle.fill")
                .foregroundStyle(isSuccess ? AppColors.successForeground : AppColors.errorForeground)

            Text(message)
                .font(AppTypography.meta)
                .foregroundStyle(.primary)
                .fixedSize(horizontal: false, vertical: true)

            Spacer()

            if let onDismiss {
                Button(action: onDismiss) {
                    Image(systemName: "xmark")
                        .font(.caption2.weight(.bold))
                        .foregroundStyle(.secondary)
                }
                .buttonStyle(.plain)
                .accessibilityLabel("关闭提示")
            }
        }
        .padding(AppSpacing.md)
        .background(
            (isSuccess ? AppColors.successBackground : AppColors.errorBackground),
            in: RoundedRectangle(cornerRadius: AppRadius.md)
        )
    }
}

/// 统一空状态/加载失败重试视图（基于原生 ContentUnavailableView）
struct ForumEmptyStateView: View {
    let title: String
    let systemImage: String
    let description: String
    var retryTitle: String?
    var onRetry: (() -> Void)?

    var body: some View {
        ContentUnavailableView {
            Label(title, systemImage: systemImage)
        } description: {
            Text(description)
        } actions: {
            if let retryTitle, let onRetry {
                Button(retryTitle, action: onRetry)
                    .buttonStyle(.borderedProminent)
            }
        }
    }
}

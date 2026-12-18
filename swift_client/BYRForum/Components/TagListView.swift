import SwiftUI

/// 帖子标签横向胶囊列表
struct TagListView: View {
    let tags: [String]

    var body: some View {
        if !tags.isEmpty {
            ScrollView(.horizontal, showsIndicators: false) {
                HStack(spacing: AppSpacing.xs) {
                    ForEach(tags, id: \.self) { tag in
                        Text("# \(tag)")
                            .font(AppTypography.tag)
                            .foregroundStyle(AppColors.tagForeground)
                            .padding(.horizontal, AppSpacing.sm)
                            .padding(.vertical, 3)
                            .background(AppColors.tagBackground, in: Capsule())
                    }
                }
            }
        }
    }
}

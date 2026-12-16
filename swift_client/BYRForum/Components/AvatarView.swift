import SwiftUI

/// 可复用的用户头像组件（支持首字占位与可选在线状态角标）
struct AvatarView: View {
    let name: String
    let status: String?
    var size: CGFloat = 36

    init(name: String, status: String? = nil, size: CGFloat = 36) {
        self.name = name
        self.status = status
        self.size = size
    }

    private var initial: String {
        let trimmed = name.trimmingCharacters(in: .whitespacesAndNewlines)
        return trimmed.first.map { String($0).uppercased() } ?? "?"
    }

    private var isOnline: Bool {
        status?.lowercased() == "online"
    }

    var body: some View {
        ZStack(alignment: .bottomTrailing) {
            Circle()
                .fill(AppColors.accent.opacity(0.16))
                .frame(width: size, height: size)
                .overlay {
                    Text(initial)
                        .font(.system(size: size * 0.44, weight: .semibold, design: .rounded))
                        .foregroundStyle(AppColors.accent)
                }

            if isOnline {
                Circle()
                    .fill(AppColors.onlineStatus)
                    .frame(width: max(8, size * 0.28), height: max(8, size * 0.28))
                    .overlay {
                        Circle()
                            .stroke(AppColors.background, lineWidth: 1.5)
                    }
            }
        }
        .accessibilityHidden(true)
    }
}

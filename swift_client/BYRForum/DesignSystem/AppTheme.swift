import SwiftUI
#if canImport(UIKit)
import UIKit
#elseif canImport(AppKit)
import AppKit
#endif

/// 全局间距常量
enum AppSpacing {
    static let xs: CGFloat = 4
    static let sm: CGFloat = 8
    static let md: CGFloat = 12
    static let lg: CGFloat = 16
    static let xl: CGFloat = 24
}

/// 全局圆角常量
enum AppRadius {
    static let sm: CGFloat = 6
    static let md: CGFloat = 10
    static let lg: CGFloat = 14
    static let pill: CGFloat = 999
}

/// 遵循系统动态字体的全局排版规范
enum AppTypography {
    static let postTitle: Font = .headline
    static let detailTitle: Font = .title2.weight(.semibold)
    static let postBody: Font = .body
    static let meta: Font = .caption
    static let tag: Font = .caption2.weight(.medium)
    static let sectionHeader: Font = .subheadline.weight(.semibold)
}

/// 跨平台语义颜色定义（自动适配浅色与深色模式）
enum AppColors {
    static var background: Color {
        #if canImport(UIKit)
        Color(uiColor: .systemBackground)
        #elseif canImport(AppKit)
        Color(nsColor: .windowBackgroundColor)
        #else
        Color.clear
        #endif
    }

    static var secondaryBackground: Color {
        #if canImport(UIKit)
        Color(uiColor: .secondarySystemGroupedBackground)
        #elseif canImport(AppKit)
        Color(nsColor: .controlBackgroundColor)
        #else
        Color.gray.opacity(0.1)
        #endif
    }

    static var groupedBackground: Color {
        #if canImport(UIKit)
        Color(uiColor: .systemGroupedBackground)
        #elseif canImport(AppKit)
        Color(nsColor: .underPageBackgroundColor)
        #else
        Color.gray.opacity(0.08)
        #endif
    }

    static let accent: Color = .accentColor
    static let likeActive: Color = .red
    static let likeInactive: Color = .secondary
    static let onlineStatus: Color = .green
    static let tagBackground: Color = .accentColor.opacity(0.12)
    static let tagForeground: Color = .accentColor
    static let errorBackground: Color = .red.opacity(0.12)
    static let errorForeground: Color = .red
    static let successBackground: Color = .green.opacity(0.12)
    static let successForeground: Color = .green
    static let divider: Color = .secondary.opacity(0.25)
}

import SwiftUI

/// 跨平台根视图分发容器
struct RootView: View {
    #if os(iOS)
    @Environment(\.horizontalSizeClass) private var horizontalSizeClass
    #endif

    var body: some View {
        #if os(macOS)
        macOSRootView()
        #elseif os(iOS)
        if horizontalSizeClass == .regular {
            iPadOSRootView()
        } else {
            iOSRootView()
        }
        #else
        iPadOSRootView()
        #endif
    }
}

import SwiftUI
import RealityKit

struct ImmersiveView: View {
    // body 위에 손 추적 객체를 추가합니다.
    @State private var handTrackingManager = HandTrackingManager()

    var body: some View {
        RealityView { content in
            // RealityKit 콘텐츠는 뒤 단계에서 추가합니다.
        }
        .task { // RealityView의 닫는 중괄호 바로 뒤
            await handTrackingManager.startTracking()
        }
    }
}

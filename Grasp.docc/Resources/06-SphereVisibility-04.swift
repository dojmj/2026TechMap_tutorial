import Foundation
import ARKit

@MainActor
final class HandTrackingManager {

    let session = ARKitSession()
    let handTracking = HandTrackingProvider()

    private let graspDetector = GraspDetector()

    let graspController = GraspController()

    private var leftGraspProgress: Float = 0
    private var rightGraspProgress: Float = 0

    func startTracking() async {
        do {
            try await session.run([
                handTracking
            ])

            await processHandUpdates()

        } catch {
            print("Hand tracking failed: \(error)")
        }
    }

    private func processHandUpdates() async {

        for await update in handTracking.anchorUpdates {

            let handAnchor = update.anchor

            guard handAnchor.isTracked else {
                setGraspProgress(0, for: handAnchor.chirality)
                updateGraspSphere()
                continue
            }

            guard let skeleton = handAnchor.handSkeleton else {
                setGraspProgress(0, for: handAnchor.chirality)
                updateGraspSphere()
                continue
            }

            let thumb = skeleton.joint(.thumbTip)
            let index = skeleton.joint(.indexFingerTip)
            let middle = skeleton.joint(.middleFingerTip)
            let ring = skeleton.joint(.ringFingerTip)
            let little = skeleton.joint(.littleFingerTip)
            let wrist = skeleton.joint(.wrist)

            let thumbPosition = getJointPosition(
                thumb,
                from: handAnchor
            )

            let indexPosition = getJointPosition(
                index,
                from: handAnchor
            )

            let middlePosition = getJointPosition(
                middle,
                from: handAnchor
            )

            let ringPosition = getJointPosition(
                ring,
                from: handAnchor
            )

            let littlePosition = getJointPosition(
                little,
                from: handAnchor
            )

            let wristPosition = getJointPosition(
                wrist,
                from: handAnchor
            )

            let thumbDistance = graspDetector.fingerDistance(
                from: thumbPosition,
                to: wristPosition
            )

            let indexDistance = graspDetector.fingerDistance(
                from: indexPosition,
                to: wristPosition
            )

            let middleDistance = graspDetector.fingerDistance(
                from: middlePosition,
                to: wristPosition
            )

            let ringDistance = graspDetector.fingerDistance(
                from: ringPosition,
                to: wristPosition
            )

            let littleDistance = graspDetector.fingerDistance(
                from: littlePosition,
                to: wristPosition
            )

            print("""
            Thumb:  \(thumbDistance)
            Index:  \(indexDistance)
            Middle: \(middleDistance)
            Ring:   \(ringDistance)
            Little: \(littleDistance)
            """)

            let graspProgress = graspDetector.graspProgress(
                thumb: thumbPosition,
                index: indexPosition,
                middle: middlePosition,
                ring: ringPosition,
                little: littlePosition,
                wrist: wristPosition
            )

            print("\(handAnchor.chirality) graspProgress: \(graspProgress)")

            setGraspProgress(graspProgress, for: handAnchor.chirality)
            updateGraspSphere()
        }
    }

    private func setGraspProgress(
        _ progress: Float,
        for chirality: HandAnchor.Chirality
    ) {
        switch chirality {
        case .left:
            leftGraspProgress = progress
        case .right:
            rightGraspProgress = progress
        }
    }

    private func updateGraspSphere() {
        let currentGraspProgress = max(
            leftGraspProgress,
            rightGraspProgress
        )

        print("current graspProgress:", currentGraspProgress)

        graspController.update(
            graspProgress: currentGraspProgress
        )
    }

    private func getJointPosition(
        _ joint: HandSkeleton.Joint,
        from handAnchor: HandAnchor
    ) -> SIMD3<Float> {

        let worldTransform =
            handAnchor.originFromAnchorTransform
            * joint.anchorFromJointTransform

        return SIMD3<Float>(
            worldTransform.columns.3.x,
            worldTransform.columns.3.y,
            worldTransform.columns.3.z
        )
    }
}

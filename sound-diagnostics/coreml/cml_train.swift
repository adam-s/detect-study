// Train Apple's MLSoundClassifier on the SAME creator-split region task the
// CLAP head was scored on, and evaluate on the SAME held-out test creators.
// Apples-to-apples: identical clips, identical unseen-creator test set.
//
//   swift coreml/cml_train.swift
//
// Prints held-out accuracy + confusion (per-class recall = the engine-recall
// story), writes the .mlmodel, and dumps per-clip scores for cov@p90 via
// SoundAnalysis in cml_score.swift.
import CreateML
import Foundation

let root = URL(fileURLWithPath: FileManager.default.currentDirectoryPath)
let cml = root.appendingPathComponent("data/training/cml")
let trainDir = cml.appendingPathComponent("train")
let testDir = cml.appendingPathComponent("test")
let modelURL = cml.appendingPathComponent("mech_region.mlmodel")

do {
    let t0 = Date()
    let train = try MLSoundClassifier.DataSource.labeledDirectories(at: trainDir)
    print("training MLSoundClassifier on \(trainDir.path) ...")
    let model = try MLSoundClassifier(trainingData: train)
    print(String(format: "trained in %.0fs", -t0.timeIntervalSinceNow))

    let test = try MLSoundClassifier.DataSource.labeledDirectories(at: testDir)
    let metrics = model.evaluation(on: test)
    let acc = 1.0 - metrics.classificationError
    print(String(format: "\nHELD-OUT accuracy: %.3f", acc))
    print("\nconfusion (rows=true, cols=predicted):")
    print(metrics.confusion)
    print("\nprecision/recall:")
    print(metrics.precisionRecall)

    try model.write(to: modelURL)
    print("\nwrote \(modelURL.path)")
} catch {
    print("ERROR: \(error)")
    exit(1)
}

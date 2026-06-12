// Per-CLIP scores from the trained MLSoundClassifier via SoundAnalysis, so the
// comparison to the CLAP head is per-clip-identical (CreateML's own evaluation
// reports per-WINDOW). For each held-out test clip: run SNClassifySoundRequest,
// average the per-window confidences -> P(engine)/P(chassis). Emit JSONL.
//
//   swift coreml/cml_score.swift
// Writes data/training/cml/cml_scores.jsonl  {id,label,p_engine,p_chassis}
import AVFoundation
import CoreML
import Foundation
import SoundAnalysis

let root = URL(fileURLWithPath: FileManager.default.currentDirectoryPath)
let cml = root.appendingPathComponent("data/training/cml")
let modelURL = cml.appendingPathComponent("mech_region.mlmodel")
let labels = try JSONSerialization.jsonObject(
    with: Data(contentsOf: cml.appendingPathComponent("test_labels.json")))
    as! [String: [String: String]]

let compiled = try MLModel.compileModel(at: modelURL)
let mlModel = try MLModel(contentsOf: compiled)

final class Collector: NSObject, SNResultsObserving {
    var sums: [String: Double] = [:]
    var engineWins = 0          // # windows where engine was top class
    var maxEngine = 0.0         // peak engine confidence over windows
    var n = 0
    func request(_ request: SNRequest, didProduce result: SNResult) {
        guard let r = result as? SNClassificationResult else { return }
        for c in r.classifications { sums[c.identifier, default: 0] += c.confidence }
        let pe = r.classification(forIdentifier: "engine")?.confidence ?? 0
        let pc = r.classification(forIdentifier: "chassis")?.confidence ?? 0
        if pe > pc { engineWins += 1 }
        maxEngine = max(maxEngine, pe)
        n += 1
    }
}

var out: [String] = []
var done = 0
for (eid, info) in labels {
    let wav = URL(fileURLWithPath: info["wav"]!)
    guard let analyzer = try? SNAudioFileAnalyzer(url: wav) else { continue }
    let req = try SNClassifySoundRequest(mlModel: mlModel)
    let col = Collector()
    do { try analyzer.add(req, withObserver: col) } catch { continue }
    analyzer.analyze()
    guard col.n > 0 else { continue }
    let pe = (col.sums["engine"] ?? 0) / Double(col.n)
    let pc = (col.sums["chassis"] ?? 0) / Double(col.n)
    let voteFrac = Double(col.engineWins) / Double(col.n)
    out.append("{\"id\":\"\(eid)\",\"label\":\"\(info["label"]!)\","
        + "\"p_engine\":\(pe),\"p_chassis\":\(pc),"
        + "\"vote_engine\":\(voteFrac),\"max_engine\":\(col.maxEngine),"
        + "\"n_win\":\(col.n)}")
    done += 1
}
try out.joined(separator: "\n")
    .write(to: cml.appendingPathComponent("cml_scores.jsonl"),
           atomically: true, encoding: .utf8)
print("scored \(done)/\(labels.count) test clips -> cml_scores.jsonl")

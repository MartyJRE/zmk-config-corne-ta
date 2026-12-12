// Plays the notes of gen_video.py into a WAV file, with the General MIDI
// instruments that macOS has.
//
// Usage: swift render_midi.swift notes.json out.wav
import AVFoundation

struct Instrument {
    let name: String
    let program: UInt8
    let volume: Float
    let pan: Float
}

let instruments = [
    Instrument(name: "harp", program: 46, volume: 0.9, pan: -0.25),
    Instrument(name: "flute", program: 73, volume: 0.8, pan: 0.1),
    Instrument(name: "strings", program: 48, volume: 0.55, pan: 0),
    Instrument(name: "cello", program: 42, volume: 0.7, pan: 0.2),
    Instrument(name: "horn", program: 60, volume: 0.5, pan: 0.3),
    Instrument(name: "timpani", program: 47, volume: 0.9, pan: -0.1),
    Instrument(name: "violin", program: 48, volume: 0.6, pan: -0.3),
    Instrument(name: "bells", program: 9, volume: 0.45, pan: 0.4),
    Instrument(name: "oboe", program: 68, volume: 0.5, pan: -0.15),
]
let bank = URL(
    fileURLWithPath:
        "/System/Library/Components/CoreAudio.component/Contents/Resources/gs_instruments.dls")
let rate = 48000.0

let input = try Data(contentsOf: URL(fileURLWithPath: CommandLine.arguments[1]))
let score = try JSONSerialization.jsonObject(with: input) as! [String: Any]
let beat = 60 / (score["bpm"] as! NSNumber).doubleValue
let seconds = (score["seconds"] as! NSNumber).doubleValue

let engine = AVAudioEngine()
let format = AVAudioFormat(standardFormatWithSampleRate: rate, channels: 2)!
let mixer = AVAudioMixerNode()
let reverb = AVAudioUnitReverb()
engine.attach(mixer)
engine.attach(reverb)
reverb.loadFactoryPreset(.largeHall2)
reverb.wetDryMix = 32
var samplers: [String: AVAudioUnitSampler] = [:]
for instrument in instruments {
    let sampler = AVAudioUnitSampler()
    engine.attach(sampler)
    engine.connect(sampler, to: mixer, format: format)
    sampler.volume = instrument.volume
    sampler.pan = instrument.pan
    samplers[instrument.name] = sampler
}
engine.connect(mixer, to: reverb, format: format)
engine.connect(reverb, to: engine.mainMixerNode, format: format)
try engine.enableManualRenderingMode(.offline, format: format, maximumFrameCount: 256)
try engine.start()
for instrument in instruments {
    try samplers[instrument.name]!.loadSoundBankInstrument(
        at: bank, program: instrument.program, bankMSB: 0x79, bankLSB: 0)
}

struct Event {
    let time: Double
    let sampler: AVAudioUnitSampler
    let pitch: UInt8
    let velocity: UInt8  // 0 ends the note
}

var events: [Event] = []
for note in score["notes"] as! [[Any]] {
    let sampler = samplers[note[0] as! String]!
    let start = (note[1] as! NSNumber).doubleValue
    let beats = (note[2] as! NSNumber).doubleValue
    let pitch = (note[3] as! NSNumber).uint8Value
    let velocity = (note[4] as! NSNumber).uint8Value
    events.append(Event(time: start * beat, sampler: sampler, pitch: pitch, velocity: velocity))
    events.append(
        Event(time: (start + beats) * beat - 0.01, sampler: sampler, pitch: pitch, velocity: 0))
}
events.sort { $0.time != $1.time ? $0.time < $1.time : $0.velocity < $1.velocity }

let file = try AVAudioFile(
    forWriting: URL(fileURLWithPath: CommandLine.arguments[2]),
    settings: [
        AVFormatIDKey: kAudioFormatLinearPCM, AVSampleRateKey: rate, AVNumberOfChannelsKey: 2,
        AVLinearPCMBitDepthKey: 24, AVLinearPCMIsFloatKey: false,
    ])
let buffer = AVAudioPCMBuffer(pcmFormat: engine.manualRenderingFormat, frameCapacity: 256)!
var next = 0
var done = 0
while Double(done) / rate < seconds {
    while next < events.count && events[next].time <= Double(done) / rate {
        let event = events[next]
        if event.velocity > 0 {
            event.sampler.startNote(event.pitch, withVelocity: event.velocity, onChannel: 0)
        } else {
            event.sampler.stopNote(event.pitch, onChannel: 0)
        }
        next += 1
    }
    guard try engine.renderOffline(256, to: buffer) == .success else {
        fatalError("the engine did not render")
    }
    try file.write(from: buffer)
    done += 256
}

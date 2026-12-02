//! Transcribes tests/audio/*.wav with a downloaded model, to compare models or check a new
//! export against its reference (tools/export-typhoon.py prints NeMo's transcripts).
//! Needs the model files, so it is ignored by default:
//!
//!   POODPIM_MODEL_DIR=<model folder> cargo test --test model_files -- --ignored --nocapture

use std::path::Path;

use poodpim::asr::OpenThaiAsr;
use poodpim::hotwords::Hotwords;

/// 16-bit PCM mono 16 kHz WAV (the clips in tests/audio).
fn read_wav(path: &Path) -> Vec<f32> {
    let b = std::fs::read(path).unwrap();
    let mut i = 12;
    while i + 8 <= b.len() {
        let id = &b[i..i + 4];
        let len = u32::from_le_bytes(b[i + 4..i + 8].try_into().unwrap()) as usize;
        if id == b"data" {
            let end = (i + 8 + len).min(b.len());
            return b[i + 8..end].chunks_exact(2).map(|c| i16::from_le_bytes([c[0], c[1]]) as f32 / 32768.0).collect();
        }
        i += 8 + len + (len & 1);
    }
    panic!("no data chunk in {}", path.display());
}

#[test]
#[ignore]
fn transcribes_the_test_clips() {
    let dir = std::env::var_os("POODPIM_MODEL_DIR").expect("set POODPIM_MODEL_DIR to a model folder");
    let mut asr = OpenThaiAsr::load(Path::new(&dir)).unwrap();
    // Without a vocabulary (greedy) and with the bundled one (beam search, where the model has it).
    let bundled = Hotwords::new(include_str!("../assets/vocabulary.txt"));
    for (name, vocab) in [("greedy", Hotwords::default()), ("vocabulary", bundled)] {
        for clip in ["tests/audio/th1.wav", "tests/audio/th_en.wav"] {
            let audio = read_wav(Path::new(clip));
            let t = std::time::Instant::now();
            let text = asr.transcribe(&audio, true, &vocab).unwrap();
            println!("{name}\t{clip}\t{:.0} ms\t{text}", t.elapsed().as_secs_f64() * 1e3);
            assert!(!text.is_empty(), "{clip}: nothing heard");
        }
    }
}

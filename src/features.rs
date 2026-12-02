//! Log-mel features matching NeMo's AudioToMelSpectrogramPreprocessor: 16 kHz, 25 ms Hann
//! window, 10 ms hop, n_fft 512, pre-emphasis 0.97, Slaney mel filters, log(x + 2^-24).
//! OpenThai2.0-ASR-Streaming: 128 mels, no normalisation. Typhoon ASR Edge: 80 mels,
//! normalised per mel band (`normalize_per_feature`).

use std::sync::{Mutex, OnceLock};

use realfft::RealFftPlanner;

pub const SAMPLE_RATE: u32 = 16_000;
const N_FFT: usize = 512;
const WIN_LENGTH: usize = 400;
const HOP_LENGTH: usize = 160;
const N_BINS: usize = N_FFT / 2 + 1;
const PREEMPH: f64 = 0.97;
const LOG_GUARD: f64 = 5.960_464_477_539_063e-8; // 2^-24

fn hz_to_mel(f: f64) -> f64 {
    let f_sp = 200.0 / 3.0;
    let min_log_hz = 1000.0;
    let min_log_mel = min_log_hz / f_sp;
    let logstep = 6.4f64.ln() / 27.0;
    if f >= min_log_hz {
        min_log_mel + (f / min_log_hz).ln() / logstep
    } else {
        f / f_sp
    }
}

fn mel_to_hz(m: f64) -> f64 {
    let f_sp = 200.0 / 3.0;
    let min_log_hz = 1000.0;
    let min_log_mel = min_log_hz / f_sp;
    let logstep = 6.4f64.ln() / 27.0;
    if m >= min_log_mel {
        min_log_hz * (logstep * (m - min_log_mel)).exp()
    } else {
        f_sp * m
    }
}

/// librosa.filters.mel(sr=16000, n_fft=512, n_mels, htk=False, norm="slaney"), row-major
/// [n_mels][N_BINS]. Made once per size.
fn mel_filterbank(n_mels: usize) -> &'static [f64] {
    static FB: Mutex<Vec<(usize, &'static [f64])>> = Mutex::new(Vec::new());
    let mut made = FB.lock().unwrap_or_else(|e| e.into_inner());
    if let Some(&(_, fb)) = made.iter().find(|(n, _)| *n == n_mels) {
        return fb;
    }
    let fb: &'static [f64] = Box::leak(make_filterbank(n_mels).into_boxed_slice());
    made.push((n_mels, fb));
    fb
}

fn make_filterbank(n_mels: usize) -> Vec<f64> {
    {
        let sr = SAMPLE_RATE as f64;
        let fftfreqs: Vec<f64> = (0..N_BINS).map(|i| i as f64 * (sr / 2.0) / (N_BINS - 1) as f64).collect();
        let (lo, hi) = (hz_to_mel(0.0), hz_to_mel(sr / 2.0));
        let mel_f: Vec<f64> = (0..n_mels + 2)
            .map(|i| mel_to_hz(lo + (hi - lo) * i as f64 / (n_mels + 1) as f64))
            .collect();
        let mut w = vec![0.0; n_mels * N_BINS];
        for m in 0..n_mels {
            let enorm = 2.0 / (mel_f[m + 2] - mel_f[m]);
            for (k, &f) in fftfreqs.iter().enumerate() {
                let lower = (f - mel_f[m]) / (mel_f[m + 1] - mel_f[m]);
                let upper = (mel_f[m + 2] - f) / (mel_f[m + 2] - mel_f[m + 1]);
                w[m * N_BINS + k] = lower.min(upper).max(0.0) * enorm;
            }
        }
        w
    }
}

/// torch.hann_window(400, periodic=False) zero-padded and centred in n_fft, as torch.stft does.
fn window() -> &'static [f64] {
    static W: OnceLock<Vec<f64>> = OnceLock::new();
    W.get_or_init(|| {
        let left = (N_FFT - WIN_LENGTH) / 2;
        let mut w = vec![0.0; N_FFT];
        for i in 0..WIN_LENGTH {
            w[left + i] = 0.5 - 0.5 * (2.0 * std::f64::consts::PI * i as f64 / (WIN_LENGTH - 1) as f64).cos();
        }
        w
    })
}

/// Returns (features in [n_mels][T] row-major order, T).
pub fn log_mel(audio: &[f32], n_mels: usize) -> (Vec<f32>, usize) {
    if audio.is_empty() {
        return (Vec::new(), 0);
    }
    let pad = N_FFT / 2;
    let mut x = vec![0.0f64; audio.len() + 2 * pad];
    x[pad] = audio[0] as f64;
    for i in 1..audio.len() {
        x[pad + i] = audio[i] as f64 - PREEMPH * audio[i - 1] as f64;
    }
    let n_frames = 1 + (x.len() - N_FFT) / HOP_LENGTH;

    let mut planner = RealFftPlanner::<f64>::new();
    let fft = planner.plan_fft_forward(N_FFT);
    let mut input = fft.make_input_vec();
    let mut spectrum = fft.make_output_vec();
    let win = window();
    let fb = mel_filterbank(n_mels);
    let mut power = vec![0.0f64; N_BINS];
    let mut out = vec![0.0f32; n_mels * n_frames];

    for t in 0..n_frames {
        let start = t * HOP_LENGTH;
        for i in 0..N_FFT {
            input[i] = x[start + i] * win[i];
        }
        fft.process(&mut input, &mut spectrum).expect("fft");
        for (p, c) in power.iter_mut().zip(spectrum.iter()) {
            *p = c.re * c.re + c.im * c.im;
        }
        for m in 0..n_mels {
            let row = &fb[m * N_BINS..(m + 1) * N_BINS];
            let e: f64 = row.iter().zip(power.iter()).map(|(a, b)| a * b).sum();
            out[m * n_frames + t] = (e + LOG_GUARD).ln() as f32;
        }
    }
    (out, n_frames)
}

/// NeMo's `normalize: per_feature`: each mel band ([n_mels][t] rows) to zero mean and unit
/// standard deviation over the utterance (std with n - 1, plus 1e-5).
pub fn normalize_per_feature(feats: &mut [f32], t: usize) {
    if t == 0 {
        return;
    }
    for row in feats.chunks_mut(t) {
        let mean = row.iter().map(|&v| v as f64).sum::<f64>() / t as f64;
        let var = if t > 1 { row.iter().map(|&v| (v as f64 - mean).powi(2)).sum::<f64>() / (t - 1) as f64 } else { 0.0 };
        let std = var.sqrt() + 1e-5;
        for v in row.iter_mut() {
            *v = ((*v as f64 - mean) / std) as f32;
        }
    }
}

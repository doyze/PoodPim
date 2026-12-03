//! Typhoon keyword boosting: the user's English terms written in English.
//!
//! Typhoon ASR Edge writes English words the way they sound in Thai ("ไลฟ์แล็ก" for LightRAG).
//! When `<typhoon model dir>/engine/` holds the model exported for the typhoon-asr engine
//! (github.com/pongib/typhoon-asr-inference: `model.safetensors`, `config.json`, `vocab.json`,
//! `tokenizer.json`, the keyword verifiers), Typhoon speech is transcribed by that engine with
//! its verified keyword pipeline and the list in `typhoon-keywords.txt` (next to the
//! vocabulary file): one entry per line, `English = ไทย | ไทย` (how it is written = how it is
//! said). An entry is written only where the verifier finds it in the audio.
//!
//! For testing (tools/typhoon-kws): `POODPIM_KEYWORDS=<file>` reads another list,
//! `POODPIM_NO_KWS=1` turns boosting off.

use std::path::{Path, PathBuf};

use anyhow::{Result, anyhow};
use typhoon_asr::{Boost, Entry, Head, Model};

/// The keyword list (`English = ไทย | ไทย` per line); `POODPIM_KEYWORDS` overrides it.
pub fn keywords_file() -> PathBuf {
    match std::env::var_os("POODPIM_KEYWORDS") {
        Some(p) => PathBuf::from(p),
        None => crate::model::app_dir(dirs::config_dir()).join("typhoon-keywords.txt"),
    }
}

pub struct Booster {
    model: Model,
    entries: Vec<Entry>,
    /// (written form, spoken forms) of every entry, for `trim_leftovers`
    forms: Vec<(String, Vec<String>)>,
}

impl Booster {
    /// `None` when `<model_dir>/engine/` has no engine model.
    pub fn load(model_dir: &Path) -> Result<Option<Self>> {
        let dir = model_dir.join("engine");
        if std::env::var_os("POODPIM_NO_KWS").is_some() || !dir.join("model.safetensors").is_file() {
            return Ok(None);
        }
        let t = std::time::Instant::now();
        let mut model = Model::load(&dir)?;
        if !model.has_ctc() {
            return Err(anyhow!("{}: no CTC head, keyword boosting needs one", dir.display()));
        }
        if let Some(b) = model.booster.as_mut() {
            // Writes the keyword one edge-snap step tighter than the default: fewer Thai
            // characters of the spoken form left next to it (measured on a user's recordings).
            b.cfg.snap = 1;
        }
        let list = std::fs::read_to_string(keywords_file()).unwrap_or_default();
        let list: String = list.lines().filter(|l| !l.trim_start().starts_with('#')).collect::<Vec<_>>().join("\n");
        let entries = typhoon_asr::parse_list(&list, false).map_err(|e| anyhow!("{}: {e}", keywords_file().display()))?;
        let forms = list
            .lines()
            .filter_map(|l| l.split_once(" = "))
            .map(|(k, f)| (k.trim().to_string(), f.split('|').map(|s| s.trim().to_string()).filter(|s| !s.is_empty()).collect()))
            .collect();
        eprintln!(
            "keyword boosting: {} entries, engine {} ({}) loaded in {} ms",
            entries.len(),
            dir.display(),
            model.backend(),
            t.elapsed().as_millis()
        );
        Ok(Some(Self { model, entries, forms }))
    }

    pub fn transcribe(&self, audio: &[f32]) -> Result<String> {
        let boost = (!self.entries.is_empty()).then_some(Boost { keywords: &[], tau: None, entries: Some(&self.entries) });
        let t = self.model.transcribe_full(audio, Head::Transducer, boost)?;
        if std::env::var_os("POODPIM_TIMING").is_some() {
            eprintln!("typhoon engine: {:.0} ms, keywords {:.0} ms, {} hits", t.timing.total_ms, t.timing.kws_ms, t.keywords.len());
        }
        Ok(trim_leftovers(&t.text, &self.forms))
    }
}

fn is_thai(c: char) -> bool {
    ('\u{0e00}'..='\u{0e7f}').contains(&c)
}

/// Vowel signs and tone marks: a character followed by one of these is not the end of a syllable.
fn is_thai_mark(c: char) -> bool {
    matches!(c, '\u{0e30}'..='\u{0e3a}' | '\u{0e47}'..='\u{0e4e}')
}

fn is_thai_consonant(c: char) -> bool {
    ('\u{0e01}'..='\u{0e2e}').contains(&c)
}

/// A boosted keyword can keep one or two Thai characters of its spoken form next to it
/// ("เอSSH", "LightRAGก"): drop them when they are where a spoken form starts (before the
/// keyword) or ends (after it).
pub fn trim_leftovers(text: &str, forms: &[(String, Vec<String>)]) -> String {
    let mut s: Vec<char> = text.chars().collect();
    for (key, spoken) in forms {
        if spoken.is_empty() {
            continue;
        }
        let k: Vec<char> = key.chars().collect();
        let mut i = s.len();
        while i >= k.len() && !k.is_empty() {
            let a = i - k.len();
            if s[a..i] != k[..] {
                i -= 1;
                continue;
            }
            // after the keyword
            for n in [2, 1] {
                let tail = s.get(i..i + n);
                if let Some(tail) = tail
                    && tail.iter().all(|&c| is_thai(c))
                    && !s.get(i + n).is_some_and(|&c| is_thai_mark(c))
                {
                    let t: String = tail.iter().collect();
                    if spoken.iter().any(|f| f.ends_with(&t)) {
                        s.drain(i..i + n);
                        break;
                    }
                }
            }
            // before it
            for n in [2, 1] {
                if a < n {
                    continue;
                }
                let head = &s[a - n..a];
                // A leading vowel (เ แ โ ใ ไ) starts a syllable; otherwise a consonant just
                // before the leftover means it may be the end of a Thai word: keep it.
                let starts_syllable = ('\u{0e40}'..='\u{0e44}').contains(&head[0]);
                if head.iter().all(|&c| is_thai(c)) && (starts_syllable || !(a > n && is_thai_consonant(s[a - n - 1]))) {
                    let h: String = head.iter().collect();
                    if spoken.iter().any(|f| f.starts_with(&h)) {
                        s.drain(a - n..a);
                        break;
                    }
                }
            }
            i = a;
        }
    }
    space_between_keywords(s, forms)
}

/// Two keywords written next to each other ("restartservice"): put a space between them.
fn space_between_keywords(mut s: Vec<char>, forms: &[(String, Vec<String>)]) -> String {
    let keys: Vec<Vec<char>> = forms.iter().map(|(k, _)| k.chars().collect()).filter(|k: &Vec<char>| !k.is_empty()).collect();
    let starts_key = |s: &[char], at: usize| keys.iter().any(|k| s[at..].starts_with(k));
    let mut i = 0;
    while i < s.len() {
        let at_word_start = i == 0 || !s[i - 1].is_ascii_alphanumeric();
        if at_word_start {
            // the longest keyword starting here, followed straight away by another keyword
            if let Some(k) = keys.iter().filter(|k| s[i..].starts_with(k)).max_by_key(|k| k.len()) {
                let end = i + k.len();
                if end < s.len() && s[end].is_ascii_alphabetic() && starts_key(&s, end) {
                    s.insert(end, ' ');
                }
                i = end;
                continue;
            }
        }
        i += 1;
    }
    s.into_iter().collect()
}

#[cfg(test)]
mod tests {
    use super::*;

    fn forms() -> Vec<(String, Vec<String>)> {
        vec![
            ("SSH".into(), vec!["เอสเอสเฮด".into()]),
            ("LightRAG".into(), vec!["ไลต์แร็ก".into()]),
            ("Docker".into(), vec!["ด็อกเกอร์".into()]),
            ("restart".into(), vec!["รีสตาร์ต".into()]),
            ("service".into(), vec!["เซอร์วิส".into()]),
            ("Git".into(), vec!["กิต".into()]),
            ("GitLab".into(), vec!["กิตแล็บ".into()]),
        ]
    }

    #[test]
    fn spaces_two_keywords_written_together() {
        assert_eq!(trim_leftovers("ก่อนrestartserviceนะ", &forms()), "ก่อนrestart serviceนะ");
        assert_eq!(trim_leftovers("ขึ้นGitLabให้", &forms()), "ขึ้นGitLabให้");
        assert_eq!(trim_leftovers("ใช้Dockerครับ", &forms()), "ใช้Dockerครับ");
    }

    #[test]
    fn drops_leftovers_of_the_spoken_form() {
        assert_eq!(trim_leftovers("เดี๋ยวเอSSH เข้า", &forms()), "เดี๋ยวSSH เข้า");
        assert_eq!(trim_leftovers("เข้าLightRAGก แล้ว", &forms()), "เข้าLightRAG แล้ว");
    }

    #[test]
    fn keeps_thai_words_next_to_a_keyword() {
        assert_eq!(trim_leftovers("ติดตั้งDocker", &forms()), "ติดตั้งDocker");
        assert_eq!(trim_leftovers("ของDockerให้", &forms()), "ของDockerให้");
    }
}

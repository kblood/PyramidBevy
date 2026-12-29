//! What is kept from one evening to the next: the record of Relic Rush, whether the dawn was seen, and how the player likes it.

use bevy::prelude::*;

#[derive(Resource, Clone, Copy, Debug, PartialEq)]
pub struct Options {
    /// 0: quick, 1: good, 2: all of it.
    pub quality: u8,
    pub sound: f32,
    pub music: f32,
    pub mouse: f32,
    pub record: u32,
    pub dawn: bool,
}
impl Default for Options {
    fn default() -> Self {
        Self { quality: if cfg!(target_family = "wasm") { 1 } else { 2 }, sound: 0.8, music: 0.7, mouse: 1.0, record: 0, dawn: false }
    }
}
impl Options {
    fn text(&self) -> String {
        format!("{} {} {} {} {} {}", self.quality, self.sound, self.music, self.mouse, self.record, u8::from(self.dawn))
    }
    /// What cannot be read is as at first.
    fn read(text: &str) -> Self {
        let n: Vec<f32> = text.split_whitespace().filter_map(|w| w.parse().ok()).filter(|n: &f32| n.is_finite()).collect();
        let or = Self::default();
        let &[quality, sound, music, mouse, record, dawn] = n.as_slice() else { return or };
        Self {
            quality: (quality as u8).min(2),
            sound: sound.clamp(0.0, 1.0),
            music: music.clamp(0.0, 1.0),
            mouse: mouse.clamp(0.2, 4.0),
            record: record.max(0.0) as u32,
            dawn: dawn > 0.0,
        }
    }
}

/// Runs of the tests read and write nothing.
#[derive(Resource)]
pub struct Forget;

pub struct SavePlugin;
impl Plugin for SavePlugin {
    fn build(&self, app: &mut App) {
        let kept = if app.world().contains_resource::<Forget>() { None } else { store::get() };
        app.insert_resource(kept.map_or_else(Options::default, |t| Options::read(&t)));
        app.add_systems(Last, |options: Res<Options>, forget: Option<Res<Forget>>| {
            if options.is_changed() && !options.is_added() && forget.is_none() {
                store::put(&options.text());
            }
        });
    }
}

#[cfg(target_family = "wasm")]
mod store {
    fn shelf() -> Option<web_sys::Storage> {
        web_sys::window()?.local_storage().ok()?
    }
    pub fn get() -> Option<String> {
        shelf()?.get_item("HollowPyramid").ok()?
    }
    pub fn put(text: &str) {
        if let Some(s) = shelf() {
            let _ = s.set_item("HollowPyramid", text);
        }
    }
}
#[cfg(not(target_family = "wasm"))]
mod store {
    use std::{env::var_os, fs, path::PathBuf};
    fn file() -> Option<PathBuf> {
        let home = var_os("LOCALAPPDATA").or(var_os("XDG_DATA_HOME")).map(PathBuf::from).or(var_os("HOME").map(|h| PathBuf::from(h).join(".local/share")))?;
        Some(home.join("HollowPyramid/kept.txt"))
    }
    pub fn get() -> Option<String> {
        fs::read_to_string(file()?).ok()
    }
    pub fn put(text: &str) {
        let Some(file) = file() else { return };
        let _ = file.parent().map(fs::create_dir_all);
        // Whole or not at all.
        let new = file.with_extension("new");
        if let Err(e) = fs::write(&new, text).and_then(|()| fs::rename(&new, &file)) {
            bevy::log::warn!("nothing was kept: {e}");
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn what_was_kept_comes_back() {
        let o = Options { quality: 0, record: 1230, dawn: true, mouse: 1.5, ..default() };
        assert_eq!(Options::read(&o.text()), o);
        assert_eq!(Options::read("rubbish 7"), Options::default());
    }
}

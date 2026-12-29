//! Sounds by name and music by stage. A silent run asks for the same sounds and plays none.

use crate::{Stage, look::Eye, save::Options};
use bevy::{
    audio::{AudioSinkPlayback, Volume},
    prelude::*,
};
use std::collections::HashMap;

/// Asks for a sound: file name without `sfx_`, how loud, and where, if it comes from somewhere.
#[derive(Message, Clone, Copy)]
pub struct Hear(&'static str, f32, Option<Vec2>);
impl Hear {
    pub fn new(name: &'static str, loud: f32) -> Self {
        Self(name, loud, None)
    }
    pub fn at(name: &'static str, loud: f32, at: Vec2) -> Self {
        Self(name, loud, Some(at))
    }
}
/// Nobody shall hear this run.
#[derive(Resource)]
pub struct Silent;

#[derive(Resource, Default)]
struct Shelf(HashMap<&'static str, Handle<AudioSource>>);
#[derive(Component)]
struct Music {
    name: &'static str,
    loud: f32,
}

pub struct SoundPlugin;
impl Plugin for SoundPlugin {
    fn build(&self, app: &mut App) {
        app.add_message::<Hear>().init_resource::<Shelf>();
        if !app.world().contains_resource::<Silent>() {
            app.add_systems(PostUpdate, (play, music));
        }
    }
}
/// A name that is known to the compiler, so that a file is only looked for once.
fn file(name: &str) -> String {
    let group = if name.starts_with("music_") || name.starts_with("sting_") { "" } else { "sfx_" };
    format!("audio/{group}{name}.ogg")
}

fn play(mut commands: Commands, mut asked: MessageReader<Hear>, mut shelf: ResMut<Shelf>, server: Res<AssetServer>, options: Res<Options>, eye: Single<&Transform, With<Eye>>, playing: Query<&AudioPlayer>, time: Res<Time<Real>>) {
    let mut there = playing.iter().count();
    for &Hear(name, loud, at) in asked.read() {
        let near = at.map_or(1.0, |a| {
            let d = a.distance(Vec2::new(eye.translation.x, eye.translation.z));
            (1.0 / (1.0 + (d / 5.0).powi(2))).max(0.0)
        });
        let loud = loud * near * options.sound;
        // What cannot be heard is not played, nor more than ears can tell apart.
        if loud < 0.02 || there > 26 {
            continue;
        }
        there += 1;
        let source = shelf.0.entry(name).or_insert_with(|| server.load(file(name))).clone();
        // Never twice quite alike.
        let speed = if name.starts_with("match") || name.starts_with("sting") || name.ends_with("loop") { 1.0 } else { 0.94 + 0.12 * (time.elapsed_secs() * 7.77).fract() };
        commands.spawn((AudioPlayer(source), PlaybackSettings::DESPAWN.with_volume(Volume::Linear(loud)).with_speed(speed)));
    }
}

fn music(
    mut commands: Commands,
    stage: Res<State<Stage>>,
    options: Res<Options>,
    server: Res<AssetServer>,
    altar: Res<crate::altar::Use>,
    beasts: Query<&crate::beasts::Beast>,
    mut all: Query<(Entity, &mut Music, Option<&mut AudioSink>)>,
    time: Res<Time<Real>>,
    mut calm: Local<f32>,
    halt: Res<crate::Halt>,
) {
    let dt = time.delta_secs().min(0.1);
    // The danger does not end with the first quiet second.
    let danger = beasts.iter().filter(|b| b.angry() && b.life > 0).count() > 0;
    *calm = if danger { 5.0 } else { (*calm - dt).max(0.0) };
    let want = match stage.get() {
        Stage::Load | Stage::Between => return,
        Stage::Title | Stage::Arrival | Stage::Gallery => "music_title",
        Stage::Maze if altar.0 => "music_altar",
        Stage::Maze if *calm > 0.0 => "music_danger",
        Stage::Maze | Stage::Wake => "music_tomb",
        Stage::Escape => "music_escape",
        Stage::Dawn => "music_dawn",
        Stage::Rush => "music_rush",
    };
    if !all.iter().any(|m| m.1.name == want) {
        let settings = PlaybackSettings::LOOP.with_volume(Volume::Linear(0.0));
        commands.spawn((Music { name: want, loud: 0.0 }, AudioPlayer::new(server.load(file(want))), settings));
    }
    for (e, mut m, sink) in &mut all {
        let on = m.name == want;
        let step = dt / if on { 1.2 } else { 1.8 };
        m.loud = (m.loud + if on { step } else { -step }).clamp(0.0, 1.0);
        if let Some(mut sink) = sink {
            sink.set_volume(Volume::Linear(m.loud * options.music * 0.8 * if halt.0 { 0.4 } else { 1.0 }));
        }
        if !on && m.loud == 0.0 {
            commands.entity(e).despawn();
        }
    }
}

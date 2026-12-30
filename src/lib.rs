//! The Hollow Pyramid: a labyrinth by torchlight.

pub mod altar;
pub mod beasts;
pub mod bot;
pub mod dice;
pub mod escape;
pub mod hero;
pub mod hud;
pub mod kit;
pub mod look;
pub mod maze;
pub mod pad;
pub mod puzzle;
pub mod save;
pub mod scenes;
pub mod shape;
pub mod sound;
pub mod tomb;

use bevy::{
    platform::time::Instant,
    prelude::*,
    render::{Render, RenderApp, render_resource::PipelineCache},
};
use std::sync::{
    Arc,
    atomic::{AtomicUsize, Ordering},
};

pub const TITLE: &str = "The Hollow Pyramid";

/// Where the picture goes: an image when nobody looks.
#[derive(Resource, Default, Clone)]
pub struct Screen {
    pub image: Option<Handle<Image>>,
    pub size: UVec2,
}

#[derive(States, Clone, Copy, Debug, Default, PartialEq, Eq, Hash)]
pub enum Stage {
    #[default]
    Load,
    /// Black, for one picture: everything of the last stage is gone before the next is built.
    Between,
    Title,
    /// The film before the first floor.
    Arrival,
    Maze,
    /// The mummy wakes.
    Wake,
    Escape,
    Dawn,
    Rush,
    Gallery,
}

impl Stage {
    /// Where a test begins; the title for every other word.
    pub fn named(name: &str) -> Self {
        match name {
            "arrival" => Self::Arrival,
            "maze" => Self::Maze,
            "wake" => Self::Wake,
            "escape" => Self::Escape,
            "dawn" => Self::Dawn,
            "rush" => Self::Rush,
            "gallery" => Self::Gallery,
            _ => Self::Title,
        }
    }
}

/// Belongs to the stage that is on, and goes with it.
#[derive(Component, Clone, Copy)]
pub struct Here;

/// From one stage to the next through black.
#[derive(Resource, Default)]
pub struct Fade {
    /// 1 is black.
    pub dark: f32,
    next: Option<Stage>,
    blinks: bool,
    /// This picture is the darkest one of a blink.
    pub black: bool,
}
impl Fade {
    pub fn to(&mut self, stage: Stage) {
        if self.next.is_none() {
            self.next = Some(stage);
        }
    }
    pub fn blink(&mut self) {
        self.blinks = true;
    }
    pub fn going(&self) -> bool {
        self.next.is_some() || self.blinks
    }
}

/// The game stands still: the menu is open.
#[derive(Resource, Default)]
pub struct Halt(pub bool);
pub fn running(halt: Res<Halt>) -> bool {
    !halt.0
}

/// Words on the screen.
#[derive(Resource, Default)]
pub struct Say {
    pub line: String,
    pub line_for: f32,
    pub big: String,
    pub big_for: f32,
    /// What the button does here, as long as it is so.
    pub hint: &'static str,
}
impl Say {
    pub fn tell(&mut self, line: impl Into<String>, seconds: f32) {
        (self.line, self.line_for) = (line.into(), seconds);
    }
}

/// How many shaders the graphics card is still being given.
#[derive(Resource, Clone, Default)]
struct Waiting(Arc<AtomicUsize>);
fn count(cache: Res<PipelineCache>, waiting: Res<Waiting>) {
    waiting.0.store(cache.waiting_pipelines().count(), Ordering::Relaxed);
}
/// A new stage stays black, and its clock stands still, until everything in it can be drawn. Or it would begin with an empty picture.
#[derive(Resource)]
pub struct Hold {
    pub on: bool,
    quiet: u32,
    pub since: Instant,
}
fn hold(mut hold: ResMut<Hold>, waiting: Res<Waiting>, stage: Res<State<Stage>>, mut clock: ResMut<Time<Virtual>>) {
    if stage.is_changed() && !matches!(stage.get(), Stage::Load | Stage::Between) {
        *hold = Hold { on: true, quiet: 0, since: Instant::now() };
        clock.pause();
    }
    if hold.on {
        hold.quiet = if waiting.0.load(Ordering::Relaxed) == 0 { hold.quiet + 1 } else { 0 };
        if hold.quiet > 8 || hold.since.elapsed().as_secs() > 25 {
            hold.on = false;
            clock.unpause();
        }
    }
}

fn fade(time: Res<Time>, hold: Res<Hold>, mut fade: ResMut<Fade>, mut next: ResMut<NextState<Stage>>, stage: Res<State<Stage>>, mut say: ResMut<Say>, dt: Res<Time<Real>>) {
    let step = time.delta_secs().max(dt.delta_secs()).min(0.05) * 2.2;
    fade.black = false;
    if *stage.get() == Stage::Between {
        let to = fade.next.take().unwrap_or(Stage::Title);
        *say = Say::default();
        next.set(to);
        return;
    }
    if fade.going() {
        fade.dark = (fade.dark + step).min(1.0);
        if fade.dark == 1.0 {
            if fade.next.is_some() {
                next.set(Stage::Between);
            } else {
                (fade.black, fade.blinks) = (true, false);
            }
        }
    } else if !hold.on {
        fade.dark = (fade.dark - step * 0.7).max(0.0);
    }
}
/// The web page round the game shows how far it is, until there is a first picture: a number of 100, then "on".
#[cfg(target_family = "wasm")]
fn tell_page(kit: Option<Res<kit::Kit>>, stage: Res<State<Stage>>, hold: Res<Hold>, fade: Res<Fade>, mut said: Local<String>) {
    if *said == "on" {
        return;
    }
    let far = match stage.get() {
        Stage::Load => format!("{:.0}", kit.map_or(0.0, |k| k.part()) * 99.0),
        Stage::Between => return,
        _ if hold.on || fade.dark > 0.9 => "100".into(),
        _ => "on".into(),
    };
    if far != *said
        && let Some(page) = web_sys::window().and_then(|w| w.document()).and_then(|d| d.document_element())
    {
        let _ = page.set_attribute("data-game", &far);
        *said = far;
    }
}
fn clear(mut commands: Commands, all: Query<Entity, With<Here>>, mut halt: ResMut<Halt>) {
    for e in &all {
        commands.entity(e).try_despawn();
    }
    halt.0 = false;
}
fn begin(kit: Option<Res<kit::Kit>>, mut fade: ResMut<Fade>, start: Res<Start>) {
    fade.dark = 1.0;
    if kit.is_some_and(|k| k.part() >= 1.0) {
        fade.to(start.0);
    }
}
/// The stage after loading.
#[derive(Resource)]
pub struct Start(pub Stage);

/// The game itself, after Bevy's plugins and the resources [`Screen`] and [`Start`].
pub fn add_game(app: &mut App) {
    let waiting = Waiting::default();
    app.insert_resource(waiting.clone());
    if let Some(render) = app.get_sub_app_mut(RenderApp) {
        render.insert_resource(waiting).add_systems(Render, count);
    }
    app.init_state::<Stage>()
        .insert_resource(Fade { dark: 1.0, ..default() })
        .init_resource::<Halt>()
        .init_resource::<Say>()
        .insert_resource(Hold { on: false, quiet: 0, since: Instant::now() })
        .add_systems(First, (hold.before(bevy::time::TimeSystems), fade.after(bevy::time::TimeSystems)))
        .add_systems(OnEnter(Stage::Between), clear)
        .add_systems(Update, begin.run_if(in_state(Stage::Load)))
        .add_plugins((save::SavePlugin, pad::PadPlugin, kit::KitPlugin, look::LookPlugin, sound::SoundPlugin))
        .add_plugins((tomb::TombPlugin, hero::HeroPlugin, beasts::BeastPlugin, altar::AltarPlugin, escape::EscapePlugin))
        .add_plugins((scenes::ScenesPlugin, hud::HudPlugin));
    #[cfg(target_family = "wasm")]
    app.add_systems(Last, tell_page);
}

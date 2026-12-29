//! Everything flat: hearts, torch, map, words, menus. The picture is always 720 units high.

use crate::{
    Fade, Halt, Say, Screen, Stage, TITLE,
    altar::{Play, RUSH, Use},
    escape::{Flight, LONG},
    hero::Explorer,
    kit::Kit,
    look::Eye,
    maze::{Cell, Edge, SEALS, cell},
    pad::{Grab, Pad},
    save::Options,
    scenes::{EXHIBITS, Show},
    sound::Hear,
    tomb::{Brazier, HEARTS, Item, MOST_HEARTS, Run, Tomb},
};
use bevy::{
    asset::RenderAssetUsages,
    prelude::*,
    render::render_resource::{Extent3d, TextureDimension, TextureFormat},
};
use std::f32::consts::PI;

const HIGH: f32 = 720.0;
const CREAM: Color = Color::srgb(1.0, 0.93, 0.78);
const GOLD: Color = Color::srgb(1.0, 0.76, 0.30);
const INK: Color = Color::srgba(0.09, 0.04, 0.07, 0.72);

/// What a node shows.
#[derive(Component, Clone, Copy, PartialEq)]
enum Slot {
    Heart(i32),
    Seal(usize),
    Torch,
    Fire,
    Gold,
    GoldText,
    Map,
    Plan,
    Arrow,
    Line,
    Big,
    Hint,
    Wish(usize),
    WishText(usize),
    Score,
    Clock,
    Left,
    Track,
    Me,
    Rock,
    Veil,
    Picture,
    Caption,
    Top,
    Bottom,
    Dark,
    Loading,
}
#[derive(Component)]
struct Menu;
#[derive(Component)]
struct Row(usize);

#[derive(Clone, Copy, PartialEq, Debug)]
pub enum Act {
    Enter,
    Rush,
    Gallery,
    Quality,
    Sound,
    Music,
    Mouse,
    Resume,
    Title,
    Quit,
}
/// The menu that is open.
#[derive(Resource, Default)]
pub struct Choice {
    pub rows: Vec<(Act, String)>,
    pub at: usize,
}
#[derive(Resource)]
struct Plan(Handle<Image>);

#[derive(SystemSet, Clone, Debug, PartialEq, Eq, Hash)]
pub struct MenuSet;
pub struct HudPlugin;
impl Plugin for HudPlugin {
    fn build(&self, app: &mut App) {
        app.init_resource::<Choice>()
            .insert_resource(UiScale(1.0))
            .add_systems(Startup, build)
            .add_systems(PreUpdate, (grab, menu, rows).chain().in_set(MenuSet).after(bevy::input::InputSystems).after(crate::pad::PadSet))
            .add_systems(PostUpdate, (scale, words, show, plan).before(bevy::ui::UiSystems::Prepare));
    }
}

fn icon(kit: &Kit, x: usize, y: usize) -> ImageNode {
    let at = Vec2::new(x as f32, y as f32) * 128.0;
    ImageNode { image: kit.icons.clone(), rect: Some(Rect::from_corners(at, at + 128.0)), ..default() }
}
fn text(kit: &Kit, size: f32, color: Color, justify: Justify) -> impl Bundle {
    (
        Text::default(),
        TextFont { font: kit.font.clone().into(), font_size: FontSize::Px(size), ..default() },
        TextLayout { justify, ..default() },
        TextColor(color),
        TextShadow { offset: Vec2::splat((size * 0.07).max(1.5)), color: Color::srgba(0.07, 0.02, 0.05, 0.85) },
    )
}
fn at(left: f32, top: f32, width: f32, height: f32) -> Node {
    Node { position_type: PositionType::Absolute, left: px(left), top: px(top), width: px(width), height: px(height), ..default() }
}
/// Over the whole width, its content in the middle.
fn band(top: f32) -> Node {
    Node { position_type: PositionType::Absolute, left: px(0.0), width: percent(100.0), top: px(top), justify_content: JustifyContent::Center, ..default() }
}
fn whole() -> Node {
    Node { position_type: PositionType::Absolute, width: percent(100.0), height: percent(100.0), ..default() }
}

fn build(mut commands: Commands, kit: Res<Kit>, mut images: ResMut<Assets<Image>>) {
    for i in 0..MOST_HEARTS {
        commands.spawn((Slot::Heart(i), at(24.0 + 40.0 * i as f32, 20.0, 38.0, 38.0), icon(&kit, 0, 0)));
    }
    for i in 0..SEALS {
        commands.spawn((Slot::Seal(i), at(24.0 + 46.0 * i as f32, 98.0, 44.0, 44.0), icon(&kit, 2, 0)));
    }
    // The torch: a bar that burns down.
    commands
        .spawn((Slot::Torch, Node { border: UiRect::all(px(3.0)), border_radius: BorderRadius::all(px(8.0)), ..at(46.0, 68.0, 160.0, 20.0) }, BackgroundColor(INK), BorderColor::all(Color::srgb(0.17, 0.09, 0.13))))
        .with_child((Slot::Fire, Node { width: percent(100.0), height: percent(100.0), border_radius: BorderRadius::all(px(5.0)), ..default() }, BackgroundColor(GOLD)));
    commands.spawn((Slot::Torch, at(20.0, 58.0, 38.0, 38.0), icon(&kit, 5, 0)));
    commands.spawn((Slot::Gold, at(24.0, 150.0, 36.0, 36.0), icon(&kit, 4, 0)));
    commands.spawn((Slot::GoldText, at(68.0, 152.0, 120.0, 34.0), text(&kit, 27.0, CREAM, Justify::Left)));
    // The map on papyrus.
    let blank = Image::new_fill(
        Extent3d { width: PLAN, height: PLAN, depth_or_array_layers: 1 },
        TextureDimension::D2,
        &[0; 4],
        TextureFormat::Rgba8UnormSrgb,
        RenderAssetUsages::all(),
    );
    let plan = images.add(blank);
    commands.insert_resource(Plan(plan.clone()));
    commands
        .spawn((Slot::Map, Node { position_type: PositionType::Absolute, ..default() }, ImageNode::new(kit.papyrus.clone())))
        .with_children(|p| {
            p.spawn((Slot::Plan, Node { position_type: PositionType::Absolute, left: percent(9.0), top: percent(9.0), width: percent(82.0), height: percent(82.0), ..default() }, ImageNode::new(plan)));
            p.spawn((Slot::Arrow, at(0.0, 0.0, 20.0, 20.0), icon(&kit, 7, 0), UiTransform::default()));
        });
    for i in 0..6 {
        let y = 180.0 + 58.0 * i as f32;
        commands.spawn((Slot::Wish(i), at(30.0, y, 50.0, 50.0), icon(&kit, i, 1)));
        commands.spawn((Slot::WishText(i), at(92.0, y + 8.0, 90.0, 40.0), text(&kit, 30.0, CREAM, Justify::Left)));
    }
    commands.spawn(band(22.0)).with_child((Slot::Score, text(&kit, 50.0, GOLD, Justify::Center)));
    commands.spawn(band(84.0)).with_children(|p| {
        p.spawn((Slot::Clock, Node { width: px(420.0), height: px(18.0), border: UiRect::all(px(3.0)), border_radius: BorderRadius::all(px(9.0)), ..default() }, BackgroundColor(INK), BorderColor::all(Color::srgb(0.17, 0.09, 0.13))))
            .with_child((Slot::Left, Node { width: percent(100.0), height: percent(100.0), border_radius: BorderRadius::all(px(6.0)), ..default() }, BackgroundColor(GOLD)));
    });
    commands.spawn(band(34.0)).with_children(|p| {
        p.spawn((Slot::Track, Node { width: px(480.0), height: px(12.0), border: UiRect::all(px(2.0)), border_radius: BorderRadius::all(px(6.0)), ..default() }, BackgroundColor(INK), BorderColor::all(GOLD)))
            .with_children(|p| {
                p.spawn((Slot::Rock, Node { border_radius: BorderRadius::all(px(12.0)), ..at(0.0, -8.0, 24.0, 24.0) }, BackgroundColor(Color::srgb(0.52, 0.42, 0.38))));
                p.spawn((Slot::Me, at(0.0, -14.0, 36.0, 36.0), icon(&kit, 5, 0)));
            });
    });
    // Films are wider than games.
    for (slot, top) in [(Slot::Top, true), (Slot::Bottom, false)] {
        let mut n = Node { position_type: PositionType::Absolute, width: percent(100.0), height: px(66.0), ..default() };
        if top { n.top = px(0.0) } else { n.bottom = px(0.0) }
        commands.spawn((slot, n, BackgroundColor(Color::BLACK)));
    }
    commands.spawn((Slot::Veil, whole(), BackgroundColor(Color::srgba(0.05, 0.02, 0.05, 0.62))));
    commands.spawn(Node { align_items: AlignItems::Center, justify_content: JustifyContent::Center, ..whole() }).with_child((
        Slot::Picture,
        Node { width: px(746.0), height: px(560.0), border: UiRect::all(px(10.0)), border_radius: BorderRadius::all(px(6.0)), margin: UiRect::bottom(px(50.0)), ..default() },
        ImageNode::new(kit.pictures[0].clone()),
        BorderColor::all(Color::srgb(0.72, 0.48, 0.16)),
    ));
    commands.spawn(band(150.0)).with_child((Slot::Big, text(&kit, 62.0, GOLD, Justify::Center)));
    let low = |bottom: f32| Node { top: Val::Auto, bottom: px(bottom), padding: UiRect::horizontal(px(60.0)), ..band(0.0) };
    commands.spawn(low(112.0)).with_child((Slot::Hint, text(&kit, 28.0, GOLD, Justify::Center)));
    commands.spawn((low(18.0), GlobalZIndex(2))).with_child((Slot::Line, text(&kit, 27.0, CREAM, Justify::Center)));
    commands.spawn(low(34.0)).with_child((Slot::Caption, text(&kit, 30.0, CREAM, Justify::Center)));
    commands.spawn((Slot::Dark, whole(), BackgroundColor(Color::BLACK), GlobalZIndex(10)));
    commands.spawn((Node { align_items: AlignItems::Center, justify_content: JustifyContent::Center, ..whole() }, GlobalZIndex(11))).with_child((Slot::Loading, text(&kit, 34.0, GOLD, Justify::Center)));
}

fn scale(mut ui: ResMut<UiScale>, screen: Res<Screen>, windows: Query<&Window>, eye: Query<Entity, (With<Eye>, Without<IsDefaultUiCamera>)>, mut commands: Commands) {
    let high = windows.iter().next().map_or(screen.size.y as f32, Window::height);
    let want = (high / HIGH).max(0.2);
    if (ui.0 - want).abs() > 0.001 {
        ui.0 = want;
    }
    for e in &eye {
        commands.entity(e).insert(IsDefaultUiCamera);
    }
}
/// The picture in units.
fn size(windows: &Query<&Window>, screen: &Screen) -> Vec2 {
    let s = windows.iter().next().map_or(screen.size.as_vec2(), Window::size);
    Vec2::new(HIGH * s.x / s.y.max(1.0), HIGH)
}

// ---- menus --------------------------------------------------------------------------------------------------------------------

fn grab(mut grab: ResMut<Grab>, stage: Res<State<Stage>>, halt: Res<Halt>, on: Res<Use>) {
    grab.set_if_neq(Grab(*stage.get() == Stage::Maze && !halt.0 && !on.0));
}

const STEP: f32 = 50.0;
/// Where row `i` is, in units.
fn place(i: usize, rows: usize, title: bool, all: Vec2) -> Rect {
    let (left, top) = if title { (64.0, 262.0) } else { ((all.x - 430.0) / 2.0, 380.0 - STEP * rows as f32 / 2.0) };
    let from = Vec2::new(left, top + STEP * i as f32);
    Rect::from_corners(from, from + Vec2::new(430.0, STEP - 5.0))
}

fn menu(
    mut pad: ResMut<Pad>,
    mut halt: ResMut<Halt>,
    mut choice: ResMut<Choice>,
    mut options: ResMut<Options>,
    mut run: ResMut<Run>,
    stage: Res<State<Stage>>,
    mut fade: ResMut<Fade>,
    mut hear: MessageWriter<Hear>,
    mut exit: MessageWriter<AppExit>,
    windows: Query<&Window>,
    screen: Res<Screen>,
    play: Option<Res<Play>>,
    time: Res<Time<Real>>,
) {
    let stage = *stage.get();
    let title = stage == Stage::Title;
    let pauses = matches!(stage, Stage::Maze | Stage::Escape | Stage::Rush);
    let was = halt.0;
    if pauses && !fade.going() {
        let over = stage == Stage::Rush && play.is_some_and(|p| p.over);
        if pad.back && over {
            fade.to(Stage::Title);
        } else if pad.back {
            halt.0 = !halt.0;
            choice.at = 0;
            pad.back = false;
        }
        // Whoever looks away finds the game as it was.
        if !over && !halt.0 && !pad.driven && windows.iter().next().is_some_and(|w| !w.focused) {
            halt.0 = true;
            choice.at = 0;
        }
    }
    if !pauses && halt.0 {
        halt.0 = false;
    }
    let part = |v: f32| "|".repeat((v * 10.0).round() as usize) + if v < 0.05 { "off" } else { "" };
    let mut rows = Vec::new();
    if title && !fade.going() || halt.0 {
        let o = &*options;
        if title {
            rows.push((Act::Enter, "Enter the pyramid".to_string()));
            rows.push((Act::Rush, if o.record > 0 { format!("Relic Rush   (best {})", o.record) } else { "Relic Rush".into() }));
            rows.push((Act::Gallery, if o.dawn { "Gallery".into() } else { "Gallery   (after the escape)".into() }));
        } else {
            rows.push((Act::Resume, "Go on".into()));
        }
        rows.push((Act::Quality, format!("Graphics: {}", ["quick", "good", "all of it"][usize::from(o.quality.min(2))])));
        rows.push((Act::Sound, format!("Sound  {}", part(o.sound))));
        rows.push((Act::Music, format!("Music  {}", part(o.music))));
        if !title {
            rows.push((Act::Mouse, format!("Mouse  {:.1}", o.mouse)));
            rows.push((Act::Title, "Leave the pyramid".into()));
        } else if cfg!(not(target_family = "wasm")) {
            rows.push((Act::Quit, "Quit".into()));
        }
    }
    let n = rows.len();
    if choice.rows != rows {
        choice.rows = rows;
    }
    if n == 0 {
        return;
    }
    let all = size(&windows, &screen);
    let under = (0..n).find(|&i| place(i, n, title, all).contains(pad.cursor * all));
    let mut at = choice.at.min(n - 1);
    if pad.moused || pad.click {
        at = under.unwrap_or(at);
    }
    if pad.step.y != 0 {
        at = (at + n).wrapping_add_signed(-pad.step.y as isize) % n;
    }
    if at != choice.at {
        choice.at = at;
        hear.write(Hear::new("pick", 0.25));
    }
    let go = pad.click && under.is_some() || pad.ok && !pad.click;
    let act = choice.rows[at].0;
    let more = if pad.step.x != 0 { pad.step.x } else { i32::from(go) };
    let turned = |v: f32, lo: f32, hi: f32, by: f32| {
        let new = v + by * more as f32;
        if new > hi + 0.01 { if go { lo } else { hi } } else { new.max(lo) }
    };
    if more != 0 && time.elapsed_secs() > 0.2 {
        let mut said = "click";
        match act {
            Act::Quality => options.quality = (i32::from(options.quality) + more).rem_euclid(3) as u8,
            Act::Sound => options.sound = turned(options.sound, 0.0, 1.0, 0.1),
            Act::Music => options.music = turned(options.music, 0.0, 1.0, 0.1),
            Act::Mouse => options.mouse = turned(options.mouse, 0.2, 3.0, 0.2),
            _ if !go => said = "",
            Act::Enter => {
                *run = Run { seed: time.elapsed().as_nanos() as u64 | 1, ..default() };
                if pad.driven {
                    run.seed = 7;
                }
                fade.to(Stage::Arrival);
                said = "gong";
            }
            Act::Rush => fade.to(Stage::Rush),
            Act::Gallery if options.dawn => fade.to(Stage::Gallery),
            Act::Gallery => said = "reject",
            Act::Resume => halt.0 = false,
            Act::Title => fade.to(Stage::Title),
            Act::Quit => {
                exit.write(AppExit::Success);
            }
        }
        if !said.is_empty() {
            hear.write(Hear::new(said, 0.6));
        }
    }
    // What was meant for the menu does nothing in the game.
    if was || halt.0 || title {
        *pad = Pad { cursor: pad.cursor, driven: pad.driven, gamepad: pad.gamepad, ..default() };
    }
}

fn rows(mut commands: Commands, choice: Res<Choice>, kit: Option<Res<Kit>>, old: Query<Entity, With<Menu>>, mut there: Query<(&Row, &mut BackgroundColor, &mut TextColor)>, stage: Res<State<Stage>>, windows: Query<&Window>, screen: Res<Screen>, mut was: Local<(Vec<(Act, String)>, bool, Vec2)>) {
    let Some(kit) = kit else { return };
    let title = *stage.get() == Stage::Title;
    let all = size(&windows, &screen);
    let now = (choice.rows.clone(), title, all);
    if *was != now {
        for e in &old {
            commands.entity(e).despawn();
        }
        let n = choice.rows.len();
        if n > 0 && title {
            commands.spawn((Menu, at(60.0, 60.0, 620.0, 190.0), text(&kit, 88.0, GOLD, Justify::Left))).insert((Text::new(TITLE.replace("Hollow ", "Hollow\n")), TextLayout { justify: Justify::Left, linebreak: LineBreak::NoWrap }));
        }
        for (i, (_, words)) in choice.rows.iter().enumerate() {
            let r = place(i, n, title, all);
            let node = Node { padding: UiRect::axes(px(16.0), px(6.0)), border_radius: BorderRadius::all(px(10.0)), ..at(r.min.x, r.min.y, r.width(), r.height()) };
            commands.spawn((Menu, Row(i), GlobalZIndex(5), node, BackgroundColor(INK), text(&kit, 28.0, CREAM, Justify::Left))).insert(Text::new(words.clone()));
        }
        *was = now;
        return;
    }
    for (r, mut b, mut c) in &mut there {
        let on = r.0 == choice.at;
        b.set_if_neq(BackgroundColor(if on { Color::srgba(0.80, 0.28, 0.12, 0.92) } else { INK }));
        c.set_if_neq(TextColor(if on { Color::WHITE } else { CREAM }));
    }
}

// ---- words and numbers -------------------------------------------------------------------------------------------------------

fn words(time: Res<Time>, halt: Res<Halt>, mut say: ResMut<Say>) {
    if !halt.0 {
        say.line_for = (say.line_for - time.delta_secs()).max(0.0);
        say.big_for = (say.big_for - time.delta_secs()).max(0.0);
    }
}

fn show(
    mut nodes: Query<(&Slot, &mut Node, Option<&mut Text>, Option<&mut TextColor>, Option<&mut ImageNode>, Option<&mut BackgroundColor>, Option<&mut UiTransform>)>,
    stage: Res<State<Stage>>,
    (halt, say, fade, hold, pad, on, run, kit, gallery): (Res<Halt>, Res<Say>, Res<Fade>, Res<crate::Hold>, Res<Pad>, Res<Use>, Res<Run>, Res<Kit>, Res<Show>),
    tomb: Option<Res<Tomb>>,
    play: Option<Res<Play>>,
    flight: Option<Res<Flight>>,
    hero: Query<&Explorer>,
    windows: Query<&Window>,
    screen: Res<Screen>,
    time: Res<Time<Real>>,
) {
    let stage = *stage.get();
    let hero = hero.iter().next();
    let tomb = tomb.filter(|_| stage == Stage::Maze);
    let walks = tomb.is_some() && !on.0;
    let film = matches!(stage, Stage::Arrival | Stage::Wake | Stage::Dawn);
    let all = size(&windows, &screen);
    let torch = hero.map_or(1.0, |h| h.torch);
    let icons = |x: usize| Some(Rect::from_corners(Vec2::new(x as f32 * 128.0, 0.0), Vec2::new(x as f32 * 128.0 + 128.0, 128.0)));
    let picture = EXHIBITS[gallery.at].0.strip_prefix("picture:").and_then(|n| n.parse::<usize>().ok()).filter(|_| stage == Stage::Gallery);
    let big_map = pad.map && walks && !halt.0;
    // Letters come and go softly.
    let soft = |left: f32| (left * 3.0).clamp(0.0, 1.0);
    for (slot, mut node, text, ink, image, back, turned) in &mut nodes {
        let mut n = node.clone();
        let mut on_it = true;
        let mut words: Option<String> = None;
        let mut clear = 1.0;
        let mut rect = None;
        match *slot {
            Slot::Heart(i) => {
                on_it = walks && i < run.hearts.max(HEARTS);
                rect = icons(usize::from(i >= run.hearts));
            }
            Slot::Seal(i) => {
                on_it = walks;
                rect = icons(if tomb.as_ref().is_some_and(|t| i < t.seals) { 2 } else { 3 });
            }
            Slot::Torch => on_it = walks,
            Slot::Fire => {
                n.width = percent((torch * 100.0).round());
                if let Some(mut b) = back {
                    let low = torch < 0.25 && time.elapsed_secs() % 0.6 < 0.3;
                    b.set_if_neq(BackgroundColor(if low { Color::srgb(0.95, 0.25, 0.12) } else { Color::srgb(1.0, 0.60, 0.16) }));
                }
            }
            Slot::Gold => on_it = walks || stage == Stage::Escape,
            Slot::GoldText => {
                on_it = walks || stage == Stage::Escape;
                words = Some(run.gold.to_string());
            }
            Slot::Map => {
                on_it = walks;
                let s = if big_map { 580.0 } else { 196.0 };
                (n.width, n.height) = (px(s), px(s));
                (n.left, n.top) = if big_map { (px((all.x - s) / 2.0), px(70.0)) } else { (px(all.x - s - 20.0), px(18.0)) };
            }
            Slot::Plan => {}
            Slot::Arrow => {
                if let (Some(t), Some(h)) = (&tomb, hero) {
                    let side = if big_map { 580.0 } else { 196.0 };
                    let s = if big_map { 34.0 } else { 20.0 };
                    let p = on_plan(t, h.at) * side * 0.82 + side * 0.09 - s / 2.0;
                    (n.left, n.top, n.width, n.height) = (px(p.x), px(p.y), px(s), px(s));
                    if let Some(mut turned) = turned {
                        turned.rotation = Rot2::radians(PI - h.yaw);
                    }
                }
            }
            Slot::Line => {
                on_it = say.line_for > 0.0;
                clear = soft(say.line_for);
                words = Some(say.line.clone());
            }
            Slot::Big => {
                on_it = say.big_for > 0.0 && !halt.0;
                clear = soft(say.big_for);
                words = Some(say.big.clone());
            }
            Slot::Hint => {
                on_it = walks && !say.hint.is_empty();
                words = Some(say.hint.into());
            }
            Slot::Wish(i) | Slot::WishText(i) => {
                let left = play.as_ref().filter(|p| !p.rush && !p.over).map(|p| p.wish.0[i]);
                on_it = left.is_some();
                let left = left.unwrap_or(0);
                clear = if left == 0 { 0.35 } else { 1.0 };
                words = Some(if left == 0 { "done".into() } else { left.to_string() });
            }
            Slot::Score => {
                on_it = play.as_ref().is_some_and(|p| p.rush && !p.over);
                words = play.as_ref().map(|p| p.score.to_string());
            }
            Slot::Clock => on_it = play.as_ref().is_some_and(|p| p.rush && !p.over),
            Slot::Left => n.width = percent(play.as_ref().map_or(0.0, |p| p.left / RUSH * 100.0)),
            Slot::Track => on_it = stage == Stage::Escape,
            Slot::Me => n.left = px(flight.as_ref().map_or(0.0, |f| f.z / LONG * 470.0 - 18.0)),
            // Behind him as far as it is near, but much larger than true.
            Slot::Rock => n.left = px(flight.as_ref().map_or(0.0, |f| (f.z / LONG * 470.0 - 22.0 - f.gap * 5.0).max(-60.0))),
            Slot::Veil => on_it = halt.0,
            Slot::Picture => {
                on_it = picture.is_some();
                if let (Some(i), Some(mut image)) = (picture, image) {
                    if image.image != kit.pictures[i] {
                        image.image = kit.pictures[i].clone();
                    }
                }
                n.display = if on_it { Display::Flex } else { Display::None };
                node.set_if_neq(n);
                continue;
            }
            Slot::Caption => {
                on_it = stage == Stage::Gallery;
                words = Some(format!("<   {}   >\nEsc: back", EXHIBITS[gallery.at].1));
            }
            Slot::Top | Slot::Bottom => on_it = film,
            Slot::Dark => {
                on_it = fade.dark > 0.0;
                if let Some(mut b) = back {
                    b.set_if_neq(BackgroundColor(Color::srgba(0.0, 0.0, 0.0, fade.dark)));
                }
                n.display = if on_it { Display::Flex } else { Display::None };
                node.set_if_neq(n);
                continue;
            }
            Slot::Loading => {
                on_it = stage == Stage::Load || hold.on && hold.since.elapsed().as_secs_f32() > 0.7;
                words = Some(if hold.on { "Lighting the torch...".into() } else { format!("Lighting the torch...  {:.0} %", kit.part() * 100.0) });
            }
        }
        n.display = if on_it { Display::Flex } else { Display::None };
        node.set_if_neq(n);
        if !on_it {
            continue;
        }
        if let (Some(mut t), Some(w)) = (text, words)
            && t.0 != w
        {
            t.0 = w;
        }
        if let Some(mut c) = ink {
            let new = c.0.with_alpha(clear);
            c.set_if_neq(TextColor(new));
        }
        if let Some(mut i) = image {
            if rect.is_some() && i.rect != rect {
                i.rect = rect;
            }
            if i.color.alpha() != clear {
                i.color = Color::WHITE.with_alpha(clear);
            }
        }
    }
}

// ---- the map ------------------------------------------------------------------------------------------------------------------

const PLAN: u32 = 256;
/// How many points of the plan a cell has.
fn grid(t: &Tomb) -> f32 {
    (PLAN as f32 - 8.0) / t.maze.w.max(t.maze.h) as f32
}
/// Where a place is on the plan, 0 to 1.
fn on_plan(t: &Tomb, at: Vec2) -> Vec2 {
    let m = Vec2::new(t.maze.w as f32, t.maze.h as f32);
    let zero = cell(0, 0).middle() - crate::maze::CELL / 2.0;
    let c = (at - zero) / crate::maze::CELL - m / 2.0;
    (c * grid(t)) / PLAN as f32 + 0.5
}

fn plan(time: Res<Time<Real>>, tomb: Option<Res<Tomb>>, plan: Res<Plan>, mut images: ResMut<Assets<Image>>, items: Query<(&Item, &GlobalTransform)>, fires: Query<&Brazier>, mut next: Local<f32>, mut was: Local<(usize, u32, usize)>, on: Res<Use>) {
    let Some(tomb) = tomb.filter(|_| !on.0) else { return };
    if time.elapsed_secs() < *next {
        return;
    }
    *next = time.elapsed_secs() + 0.2;
    let now = (tomb.seen.iter().filter(|s| **s).count(), tomb.changed, items.iter().count());
    if *was == now {
        return;
    }
    *was = now;
    let Some(mut image) = images.get_mut(&plan.0) else { return };
    let Some(data) = image.data.as_mut() else { return };
    data.fill(0);
    let g = grid(&tomb);
    let mut fill = |from: Vec2, to: Vec2, c: [u8; 4]| {
        let max = PLAN as f32;
        for y in from.y.max(0.0) as u32..to.y.min(max) as u32 {
            for x in from.x.max(0.0) as u32..to.x.min(max) as u32 {
                let i = ((y * PLAN + x) * 4) as usize;
                data[i..i + 4].copy_from_slice(&c);
            }
        }
    };
    let seen = |c: Cell| tomb.maze.inside(c) && tomb.seen[tomb.index(c)];
    let spot = |at: Vec2| on_plan(&tomb, at) * PLAN as f32;
    for c in tomb.maze.cells().filter(|c| seen(*c)) {
        let p = spot(c.middle());
        fill(p - g / 2.0, p + g / 2.0 + 0.5, [150, 92, 44, 70]);
    }
    for e in tomb.maze.edges().filter(|e: &Edge| !tomb.maze.open(*e) && e.cells().into_iter().any(seen)) {
        let p = spot(e.middle());
        let half = if e.across { Vec2::new(g / 2.0 + 1.5, 1.6) } else { Vec2::new(1.6, g / 2.0 + 1.5) };
        fill(p - half, p + half, [70, 34, 22, 255]);
    }
    let r = Vec2::splat(g * 0.2);
    let mut mark = |at: Vec2, c: [u8; 4], big: f32| {
        if seen(Cell::of(at)) {
            let p = spot(at);
            fill(p - r * big - 1.5, p + r * big + 1.5, [70, 34, 22, 255]);
            fill(p - r * big, p + r * big, c);
        }
    };
    mark(tomb.altar(), [90, 190, 190, 255], 1.7);
    for b in fires.iter() {
        mark(b.at, if b.lit { [255, 150, 40, 255] } else { [120, 100, 90, 255] }, 0.8);
    }
    for (i, at) in &items {
        let at = at.translation();
        match i {
            Item::Seal => mark(Vec2::new(at.x, at.z), [255, 214, 70, 255], 1.2),
            Item::Heart => mark(Vec2::new(at.x, at.z), [220, 40, 50, 255], 0.7),
            Item::Gold => {}
        }
    }
}

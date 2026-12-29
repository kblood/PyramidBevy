//! The relic board as one sees it: on the altar of each floor, and by itself in Relic Rush.

use crate::{
    Fade, Halt, Here, Say, Stage,
    hero::Explorer,
    kit::{Figure, Kit, RELICS, Stone as Rock, plain, prop},
    look::{Burst, Fly, Mood, Shot},
    maze::SEALS,
    pad::Pad,
    puzzle::{At, Board, N, SUN_STONE, Stone, Wish},
    save::Options,
    shape::Shape,
    sound::Hear,
    tomb::Tomb,
};
use bevy::prelude::*;

/// The altar of a floor.
#[derive(Component)]
pub struct Table;
/// The player stands at it and plays.
#[derive(Resource, Default)]
pub struct Use(pub bool);

const P: f32 = 0.168;
const TOP: f32 = 0.95;
const SIZE: f32 = 0.88;
pub const RUSH: f32 = 60.0;

#[derive(Clone, Copy, PartialEq, Debug)]
enum Phase {
    Quiet,
    /// Two stones change places; if nothing came of it they go back.
    Swap(At, At, f32, bool),
    Fall(f32),
}
#[derive(Resource)]
pub struct Play {
    pub board: Board,
    stones: [[Entity; N]; N],
    pub at: At,
    pub chosen: Option<At>,
    phase: Phase,
    pub chain: u32,
    pub wish: Wish,
    pub rush: bool,
    pub score: u32,
    pub left: f32,
    pub best_chain: u32,
    middle: Vec3,
    /// Seconds without a move, for the hint.
    idle: f32,
    last: Option<[At; 2]>,
    held: Option<At>,
    pub over: bool,
}
impl Play {
    pub fn quiet(&self) -> bool {
        self.phase == Phase::Quiet && !self.over
    }
    fn place(&self, at: At) -> Vec3 {
        self.middle + spot(at)
    }
}
fn spot((x, y): At) -> Vec3 {
    let m = (N as f32 - 1.0) / 2.0;
    Vec3::new((x as f32 - m) * P, 0.045, (y as f32 - m) * P)
}
#[derive(Component)]
struct Piece {
    from: Vec3,
    to: Vec3,
    since: f32,
    long: f32,
    hop: f32,
}
#[derive(Component)]
struct Gone(f32);
#[derive(Component)]
struct Pointer;
#[derive(Component)]
struct Chosen;
/// Everything of the board, for clearing it away.
#[derive(Component)]
struct OfBoard;

pub struct AltarPlugin;
impl Plugin for AltarPlugin {
    fn build(&self, app: &mut App) {
        app.init_resource::<Use>()
            .add_systems(OnEnter(Stage::Rush), rush)
            .add_systems(OnEnter(Stage::Between), |mut commands: Commands, mut u: ResMut<Use>| {
                commands.remove_resource::<Play>();
                u.0 = false;
            })
            .add_systems(Update, step_up.run_if(in_state(Stage::Maze)).run_if(crate::running))
            .add_systems(Update, (hand, game, pieces, marks, view).chain().distributive_run_if(resource_exists::<Play>).run_if(crate::running));
    }
}

fn lay(commands: &mut Commands, kit: &Kit, meshes: &mut Assets<Mesh>, paints: &mut Assets<StandardMaterial>, middle: Vec3, seed: u64, wish: Wish, rush: bool) {
    let board = Board::new(seed);
    let mut slab = Shape::default();
    let half = P * N as f32 / 2.0 + 0.012;
    slab.block(Vec3::new(-half, -0.03, -half), Vec3::new(half, 0.012, half), 0.008, 0.6, &|p, _| {
        let cell = ((p.x / P + 100.0).floor() + (p.z / P + 100.0).floor()) as i32;
        let c = if cell % 2 == 0 { 0.13 } else { 0.18 };
        [c, c * 0.85, c * 1.15, 1.0]
    });
    let gold = paints.add(StandardMaterial { base_color: Color::srgb(0.95, 0.66, 0.22), metallic: 0.9, perceptual_roughness: 0.3, ..default() });
    let mut rim = Shape::default();
    for (x, z, w, d) in [(0.0, half + 0.02, half + 0.04, 0.02), (0.0, -half - 0.02, half + 0.04, 0.02), (half + 0.02, 0.0, 0.02, half), (-half - 0.02, 0.0, 0.02, half)] {
        rim.block(Vec3::new(x - w, -0.03, z - d), Vec3::new(x + w, 0.045, z + d), 0.01, 1.0, &|_, _| [1.0; 4]);
    }
    let base = Transform::from_translation(middle);
    commands.spawn((Here, OfBoard, Mesh3d(meshes.add(slab.mesh())), MeshMaterial3d(kit.stone[&Rock::Limestone].clone()), base));
    commands.spawn((Here, OfBoard, Mesh3d(meshes.add(rim.mesh())), MeshMaterial3d(gold), base));
    let mut frame = Shape::default();
    let (o, i) = (P * 0.52, P * 0.45);
    for (a, b) in [((-o, -o), (o, -i)), ((-o, i), (o, o)), ((-o, -i), (-i, i)), ((i, -i), (o, i))] {
        frame.block(Vec3::new(a.0, 0.0, a.1), Vec3::new(b.0, 0.015, b.1), 0.003, 1.0, &|_, _| [1.0; 4]);
    }
    let frame = meshes.add(frame.mesh());
    let mut light = |c: LinearRgba| paints.add(StandardMaterial { base_color: c.into(), unlit: true, ..default() });
    commands.spawn((Here, OfBoard, Pointer, Mesh3d(frame.clone()), MeshMaterial3d(light(LinearRgba::rgb(1.6, 1.4, 1.0))), base, plain()));
    commands.spawn((Here, OfBoard, Chosen, Mesh3d(frame), MeshMaterial3d(light(LinearRgba::rgb(4.0, 2.0, 0.4))), base.with_scale(Vec3::splat(1.1)), Visibility::Hidden, plain()));
    // A lamp over the board, so that the colours are what they are.
    commands.spawn((
        Here,
        OfBoard,
        PointLight { color: Color::linear_rgb(1.0, 0.86, 0.68), intensity: 60_000.0, range: 5.0, radius: 0.2, shadow_maps_enabled: false, ..default() },
        Transform::from_translation(middle + Vec3::new(-0.5, 1.15, 0.7)),
    ));
    let mut stones = [[Entity::PLACEHOLDER; N]; N];
    for (y, row) in stones.iter_mut().enumerate() {
        for (x, e) in row.iter_mut().enumerate() {
            let to = middle + spot((x, y));
            *e = piece(commands, kit, board.at((x, y)), to + Vec3::Y * 0.9, to, 0.35 + 0.035 * (x + y) as f32);
        }
    }
    let at = (N / 2, N / 2);
    commands.insert_resource(Play {
        board,
        stones,
        at,
        chosen: None,
        phase: Phase::Fall(0.75),
        chain: 0,
        wish,
        rush,
        score: 0,
        left: RUSH,
        best_chain: 0,
        middle,
        idle: 0.0,
        last: None,
        held: None,
        over: false,
    });
}
fn piece(commands: &mut Commands, kit: &Kit, stone: Stone, from: Vec3, to: Vec3, long: f32) -> Entity {
    let at = Transform::from_translation(from).with_scale(Vec3::splat(SIZE));
    commands.spawn((Here, OfBoard, Piece { from, to, since: 0.0, long, hop: 0.0 }, prop(kit, RELICS[usize::from(stone)], at))).id()
}

/// In the labyrinth: at the altar the button begins the game.
fn step_up(
    mut commands: Commands,
    pad: Res<Pad>,
    kit: Res<Kit>,
    mut meshes: ResMut<Assets<Mesh>>,
    mut paints: ResMut<Assets<StandardMaterial>>,
    tomb: Res<Tomb>,
    hero: Single<(&mut Explorer, &mut Figure)>,
    mut on: ResMut<Use>,
    mut say: ResMut<Say>,
    mut hear: MessageWriter<Hear>,
    play: Option<Res<Play>>,
) {
    let (mut h, mut f) = hero.into_inner();
    let near = h.at.distance(tomb.altar()) < 1.9 && h.dead == 0.0 && !tomb.open;
    say.hint = match () {
        _ if on.0 || !near => "",
        _ if tomb.king => "The guardian will not let you",
        _ if tomb.seals < SEALS => "The altar wants three seals",
        _ => "Lay the relics",
    };
    if near && !on.0 && !tomb.king && tomb.seals >= SEALS && (pad.swing || pad.ok) && play.is_none() {
        on.0 = true;
        let to = tomb.altar() - h.at;
        h.yaw = to.x.atan2(to.y);
        f.free();
        hear.write(Hear::new("seal", 0.6));
        say.tell("Three in a row. Four leave a sun stone.", 6.0);
        let middle = Vec3::new(tomb.altar().x, TOP + 0.03, tomb.altar().y);
        let mut dice = tomb.dice;
        lay(&mut commands, &kit, &mut meshes, &mut paints, middle, u64::from(dice.next()), tomb.wish, false);
    }
    if on.0 {
        f.go("reach", 1.0);
    }
}

fn rush(mut commands: Commands, kit: Res<Kit>, mut meshes: ResMut<Assets<Mesh>>, mut paints: ResMut<Assets<StandardMaterial>>, mut mood: ResMut<Mood>, mut shot: ResMut<Shot>, time: Res<Time<Real>>, forget: Option<Res<crate::save::Forget>>) {
    *mood = Mood::Tomb(0);
    crate::scenes::chamber(&mut commands, &kit, &mut meshes, 0.0);
    commands.spawn((Here, prop(&kit, "altar", Transform::default())));
    let middle = Vec3::new(0.0, TOP + 0.03, 0.0);
    let seed = if forget.is_some() { 5 } else { time.elapsed().as_nanos() as u64 };
    lay(&mut commands, &kit, &mut meshes, &mut paints, middle, seed, Wish([0; 6]), true);
    (shot.from, shot.to, shot.wide) = (Vec3::new(0.0, 2.6, 3.6), middle, 45.0);
}

/// What the player's hand does: mouse, or the pointer moved by keys.
fn hand(pad: Res<Pad>, mut play: ResMut<Play>, eye: Single<(&Camera, &GlobalTransform), With<crate::look::Eye>>, mut hear: MessageWriter<Hear>, screen: Res<crate::Screen>, windows: Query<&Window>) {
    if !play.quiet() {
        play.held = None;
        return;
    }
    let (camera, at) = *eye;
    let size = windows.iter().next().map_or(screen.size.as_vec2(), Window::size);
    let under = camera.viewport_to_world(at, pad.cursor * size).ok().and_then(|ray| {
        let t = (play.middle.y + 0.04 - ray.origin.y) / ray.direction.y;
        let p = (ray.origin + *ray.direction * t - play.middle) / P + N as f32 / 2.0;
        (t > 0.0 && p.x >= 0.0 && p.z >= 0.0 && p.x < N as f32 && p.z < N as f32).then_some((p.x as usize, p.z as usize))
    });
    let mut swap = None;
    if let Some(u) = under {
        if pad.moused || pad.click {
            play.at = u;
        }
        if pad.click {
            match play.chosen {
                Some(c) if c == u => play.chosen = None,
                Some(c) if Board::neighbours(c, u) => swap = Some((c, u)),
                _ => {
                    (play.chosen, play.held) = (Some(u), Some(u));
                    hear.write(Hear::new("pick", 0.5));
                }
            }
        } else if pad.held
            && let Some(h) = play.held
            && Board::neighbours(h, u)
        {
            swap = Some((h, u));
        }
    }
    if !pad.held {
        play.held = None;
    }
    if pad.step != IVec2::ZERO {
        let n = N as i32 - 1;
        let to = ((play.at.0 as i32 + pad.step.x).clamp(0, n) as usize, (play.at.1 as i32 - pad.step.y).clamp(0, n) as usize);
        match play.chosen {
            Some(c) if c == play.at && Board::neighbours(c, to) => swap = Some((c, to)),
            _ => play.at = to,
        }
    }
    if pad.ok && !pad.click {
        let at = play.at;
        play.chosen = if play.chosen == Some(at) { None } else { Some(at) };
        hear.write(Hear::new("pick", 0.5));
    }
    if let Some((a, b)) = swap {
        let good = play.board.swap(a, b);
        play.phase = Phase::Swap(a, b, 0.0, good);
        (play.chosen, play.held, play.idle, play.chain, play.at) = (None, None, 0.0, 0, b);
        play.last = Some([a, b]);
        hear.write(Hear::new("swap", 0.6));
    }
}

fn game(
    mut commands: Commands,
    time: Res<Time>,
    kit: Res<Kit>,
    mut play: ResMut<Play>,
    mut pieces: Query<&mut Piece>,
    board: Query<Entity, With<OfBoard>>,
    mut on: ResMut<Use>,
    mut tomb: Option<ResMut<Tomb>>,
    mut options: ResMut<Options>,
    mut say: ResMut<Say>,
    mut hear: MessageWriter<Hear>,
    mut fly: MessageWriter<Fly>,
    mut shot: ResMut<Shot>,
    pad: Res<Pad>,
    mut fade: ResMut<Fade>,
    halt: Res<Halt>,
) {
    let dt = time.delta_secs();
    let play = &mut *play;
    let mut send = |e: Entity, from: Vec3, to: Vec3, long: f32, hop: f32| {
        if let Ok(mut p) = pieces.get_mut(e) {
            *p = Piece { from, to, since: 0.0, long, hop };
        }
    };
    if play.rush && !play.over {
        let was = play.left;
        play.left = (play.left - if play.phase == Phase::Fall(0.75) { 0.0 } else { dt }).max(0.0);
        if was.ceil() != play.left.ceil() && play.left < 10.0 {
            hear.write(Hear::new("tick", 0.7));
        }
        if play.left == 0.0 && play.phase == Phase::Quiet {
            play.over = true;
            let new = play.score > options.record;
            if new {
                options.record = play.score;
            }
            hear.write(Hear::new(if new { "sting_win" } else { "gong" }, 0.9));
            say.big = if new { format!("New record: {}", play.score) } else { format!("{} points", play.score) };
            say.big_for = 1e9;
            say.tell(format!("Best chain {}.  Record {}.  Once more?", play.best_chain, options.record), 1e9);
        }
    }
    if play.over {
        play.idle += dt;
        if play.rush && play.idle > 0.8 && pad.ok && !fade.going() && !halt.0 {
            fade.to(Stage::Rush);
        }
        return;
    }
    match play.phase {
        Phase::Quiet => {
            play.idle += dt;
            if play.board.stuck() {
                say.tell("Nothing fits any more: the relics are laid anew", 3.0);
                hear.write(Hear::new("rumble", 0.4));
                for y in 0..N {
                    for x in 0..N {
                        commands.entity(play.stones[y][x]).insert(Gone(0.0));
                        let to = play.place((x, y));
                        play.stones[y][x] = piece(&mut commands, &kit, play.board.at((x, y)), to + Vec3::Y * 0.9, to, 0.5);
                    }
                }
                play.phase = Phase::Fall(0.6);
            } else if play.idle > 7.0
                && let Some((a, b)) = play.board.a_move()
            {
                // Two stones that would fit hop.
                play.idle = 4.5;
                for s in [a, b] {
                    let to = play.place(s);
                    send(play.stones[s.1][s.0], to, to, 0.45, 0.05);
                }
            }
        }
        Phase::Swap(a, b, t, good) => {
            if t == 0.0 {
                let (pa, pb) = (play.place(a), play.place(b));
                send(play.stones[a.1][a.0], pa, pb, 0.2, 0.05);
                send(play.stones[b.1][b.0], pb, pa, 0.2, 0.0);
            }
            play.phase = Phase::Swap(a, b, t + dt, good);
            if t + dt >= 0.21 {
                if good {
                    let (ea, eb) = (play.stones[a.1][a.0], play.stones[b.1][b.0]);
                    play.stones[a.1][a.0] = eb;
                    play.stones[b.1][b.0] = ea;
                    play.phase = Phase::Fall(0.0);
                } else {
                    let (pa, pb) = (play.place(a), play.place(b));
                    send(play.stones[a.1][a.0], pb, pa, 0.2, 0.0);
                    send(play.stones[b.1][b.0], pa, pb, 0.2, 0.05);
                    hear.write(Hear::new("reject", 0.6));
                    play.phase = Phase::Fall(0.22);
                }
            }
        }
        Phase::Fall(t) if t > 0.0 => {
            play.phase = Phase::Fall((t - dt).max(0.0));
        }
        Phase::Fall(_) => {
            let last = play.last.take();
            let Some(round) = play.board.round(last) else {
                play.phase = Phase::Quiet;
                if !play.rush && play.wish.done() {
                    play.over = true;
                    on.0 = false;
                    for e in &board {
                        commands.entity(e).insert(Gone(0.0));
                    }
                    if let Some(tomb) = &mut tomb {
                        tomb.open = true;
                        tomb.changed += 1;
                    }
                    hear.write(Hear::new("sting_win", 0.9));
                    say.big = "The way is open".into();
                    say.big_for = 3.0;
                    say.tell("Go through the great door in the north", 6.0);
                    commands.remove_resource::<Play>();
                }
                return;
            };
            play.chain += 1;
            play.best_chain = play.best_chain.max(play.chain);
            let note = ["match_1", "match_2", "match_3", "match_4", "match_5"][(play.chain as usize - 1).min(4)];
            hear.write(Hear::new(note, 0.8));
            for &(at, s) in &round.taken {
                play.wish.take(s);
                play.score += 10 * play.chain;
                commands.entity(play.stones[at.1][at.0]).insert(Gone(0.0));
                fly.write(Fly(Burst::Star, play.place(at) + Vec3::Y * 0.04, 1, 0.35));
            }
            for &at in &round.blazed {
                hear.write(Hear::new("special", 0.9));
                shot.shake = 0.03;
                for i in 0..N {
                    fly.write(Fly(Burst::Spark, play.place((i, at.1)), 3, 0.5));
                    fly.write(Fly(Burst::Spark, play.place((at.0, i)), 3, 0.5));
                }
            }
            if play.chain >= 3 {
                say.big = format!("Chain x{}", play.chain);
                say.big_for = 0.9;
            }
            for &at in &round.made {
                let to = play.place(at);
                play.stones[at.1][at.0] = piece(&mut commands, &kit, SUN_STONE, to + Vec3::Y * 0.02, to, 0.2);
                hear.write(Hear::new("special", 0.5));
            }
            for &(x, from, to, stone) in &round.fell {
                let end = play.place((x, to));
                let long = 0.18 + 0.055 * (to as i32 - from) as f32;
                if from >= 0 {
                    let e = play.stones[from as usize][x];
                    play.stones[to][x] = e;
                    send(e, play.place((x, from as usize)), end, long, 0.0);
                } else {
                    let start = play.place((x, 0)) + Vec3::new(0.0, 0.14 - 0.10 * from as f32, from as f32 * P * 0.6);
                    play.stones[to][x] = piece(&mut commands, &kit, stone, start, end, long);
                }
            }
            play.phase = Phase::Fall(0.52);
        }
    }
}

fn pieces(mut commands: Commands, time: Res<Time>, mut all: Query<(Entity, &mut Piece, &mut Transform, Option<&mut Gone>)>, mut rest: Query<(Entity, &mut Gone, &mut Transform), Without<Piece>>) {
    let dt = time.delta_secs();
    for (e, mut p, mut at, gone) in &mut all {
        p.since += dt;
        let t = (p.since / p.long).min(1.0);
        // Falls ever faster and gives a little when it lands.
        let s = t * t * (3.0 - 2.0 * t);
        at.translation = p.from.lerp(p.to, s) + Vec3::Y * p.hop * (t * std::f32::consts::PI).sin();
        if let Some(mut g) = gone {
            g.0 += dt;
            let t = g.0 / 0.24;
            at.scale = Vec3::splat(SIZE * (1.0 + 0.5 * t) * (1.0 - t * t).max(0.001));
            at.translation.y += t * 0.10;
            at.rotation = Quat::from_rotation_y(t * 2.0);
            if t >= 1.0 {
                commands.entity(e).try_despawn();
            }
        }
    }
    for (e, mut g, mut at) in &mut rest {
        g.0 += dt;
        at.scale = Vec3::splat((1.0 - g.0 / 0.4).max(0.001));
        if g.0 >= 0.4 {
            commands.entity(e).try_despawn();
        }
    }
}

fn marks(play: Res<Play>, mut pointer: Query<&mut Transform, (With<Pointer>, Without<Chosen>)>, mut chosen: Query<(&mut Transform, &mut Visibility), With<Chosen>>) {
    for mut p in &mut pointer {
        let to = play.place(play.at) + Vec3::Y * 0.012;
        p.translation = p.translation.lerp(to, 0.45);
    }
    for (mut c, mut seen) in &mut chosen {
        *seen = if play.chosen.is_some() { Visibility::Inherited } else { Visibility::Hidden };
        if let Some(at) = play.chosen {
            c.translation = play.place(at) + Vec3::Y * 0.02;
        }
    }
}

fn view(time: Res<Time>, play: Res<Play>, on: Res<Use>, mut shot: ResMut<Shot>) {
    if !on.0 && !play.rush {
        return;
    }
    let ease = 1.0 - (-4.0 * time.delta_secs()).exp();
    let t = time.elapsed_secs();
    let from = play.middle + Vec3::new((t * 0.4).sin() * 0.02, 1.36, 0.94);
    let to = play.middle + Vec3::new(0.0, 0.0, 0.03);
    (shot.from, shot.to) = (shot.from.lerp(from, ease), shot.to.lerp(to, ease));
    shot.wide += (46.0 - shot.wide) * ease;
}

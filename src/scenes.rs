//! Title, films and gallery. A film is a list of camera shots and what the figures do by the clock.

use crate::{
    Fade, Here, Say, Stage,
    hero::torch_for,
    kit::{Figure, Kit, MODELS, Stone, figure, prop},
    look::{Burst, Fly, Mood, Shot, dune, fire, outside},
    maze::HIGH,
    pad::Pad,
    save::Options,
    shape::Shape,
    sound::Hear,
    tomb::{Run, grime},
};
use bevy::prelude::*;
use std::f32::consts::{FRAC_PI_2, PI, TAU};

/// Seconds since the film began.
#[derive(Resource, Default)]
pub struct Reel(pub f32);
#[derive(Component)]
struct Walker;
#[derive(Component)]
struct Friend;
#[derive(Component)]
struct Lid;
#[derive(Component)]
struct Gate;

/// From when, camera from here to there, looking from here to there, how wide, how long.
struct Take {
    from: f32,
    to: f32,
    eye: [Vec3; 2],
    see: [Vec3; 2],
    wide: f32,
}
const fn v(x: f32, y: f32, z: f32) -> Vec3 {
    Vec3::new(x, y, z)
}
fn film(takes: &[Take], t: f32, shot: &mut Shot) {
    let Some(take) = takes.iter().rev().find(|k| t >= k.from).or(takes.first()) else { return };
    let p = ((t - take.from) / (take.to - take.from)).clamp(0.0, 1.0);
    let p = p * p * (3.0 - 2.0 * p) * 0.6 + p * 0.4;
    shot.from = take.eye[0].lerp(take.eye[1], p);
    shot.to = take.see[0].lerp(take.see[1], p);
    shot.wide = take.wide;
}

pub struct ScenesPlugin;
impl Plugin for ScenesPlugin {
    fn build(&self, app: &mut App) {
        app.init_resource::<Reel>()
            .init_resource::<Show>()
            .add_systems(OnEnter(Stage::Between), |mut r: ResMut<Reel>| r.0 = 0.0)
            .add_systems(OnEnter(Stage::Title), title_set)
            .add_systems(OnEnter(Stage::Arrival), arrival_set)
            .add_systems(OnEnter(Stage::Wake), wake_set)
            .add_systems(OnEnter(Stage::Dawn), dawn_set)
            .add_systems(OnEnter(Stage::Gallery), gallery_set)
            .add_systems(
                Update,
                (
                    title.run_if(in_state(Stage::Title)),
                    arrival.run_if(in_state(Stage::Arrival)),
                    wake.run_if(in_state(Stage::Wake)),
                    dawn.run_if(in_state(Stage::Dawn)),
                    gallery.run_if(in_state(Stage::Gallery)),
                )
                    .run_if(crate::running),
            );
    }
}

fn walk_to(at: &mut Transform, f: &mut Figure, path: &[(f32, Vec2)], t: f32, ground: &dyn Fn(Vec2) -> f32) {
    let i = path.iter().rposition(|p| t >= p.0).unwrap_or(0);
    let (a, b) = (path[i], path.get(i + 1).copied().unwrap_or(path[i]));
    let p = if b.0 > a.0 { ((t - a.0) / (b.0 - a.0)).clamp(0.0, 1.0) } else { 0.0 };
    let here = a.1.lerp(b.1, p);
    let v = if b.0 > a.0 { a.1.distance(b.1) / (b.0 - a.0) } else { 0.0 };
    at.translation = Vec3::new(here.x, ground(here), here.y);
    if v > 0.1 {
        let d = b.1 - a.1;
        at.rotation = at.rotation.slerp(Quat::from_rotation_y(d.x.atan2(d.y)), 0.12);
        if v > 3.0 { f.go("run", v / 4.6) } else { f.go("walk", v / 1.8) }
    } else {
        f.go("idle", 1.0);
    }
}
/// The sand, and the steps of the portal: eight of 0.32 m from z = 2.6 to the door.
fn ground(p: Vec2) -> f32 {
    dune(p.x, p.y)
}

// ---- title ----------------------------------------------------------------------------------------------------------------

fn title_set(mut commands: Commands, kit: Res<Kit>, mut meshes: ResMut<Assets<Mesh>>, mut mood: ResMut<Mood>, options: Res<Options>) {
    // Once the dawn was seen it is morning here.
    *mood = if options.dawn { Mood::Dawn } else { Mood::Dusk };
    outside(&mut commands, &kit, &mut meshes, *mood, Here);
    let at = Vec2::new(-1.9, 21.0);
    commands.spawn((Here, Walker, figure(&kit, "explorer", "idle", Transform::from_xyz(at.x, ground(at), at.y).with_rotation(Quat::from_rotation_y(PI * 0.93)))));
    torch_for(&mut commands, &kit, false);
    if options.dawn {
        let at = Vec2::new(-0.4, 20.6);
        commands.spawn((Here, Friend, figure(&kit, "mummy", "idle", Transform::from_xyz(at.x, ground(at), at.y).with_rotation(Quat::from_rotation_y(-2.5)))));
    }
}
fn title(time: Res<Time>, mut reel: ResMut<Reel>, mut shot: ResMut<Shot>, mut friend: Query<&mut Figure, With<Friend>>) {
    reel.0 += time.delta_secs();
    let t = reel.0;
    let sway = (t * 0.09).sin();
    shot.from = Vec3::new(-4.6 + sway * 1.6, 2.3 + 0.25 * (t * 0.13).sin(), 27.5);
    shot.to = Vec3::new(-3.4 + sway * 0.7, 4.3, 0.0);
    shot.wide = 52.0;
    for mut f in &mut friend {
        if (t % 9.0) < time.delta_secs() {
            f.act("wave");
        }
    }
}

// ---- arrival ----------------------------------------------------------------------------------------------------------------

fn arrival_set(mut commands: Commands, kit: Res<Kit>, mut meshes: ResMut<Assets<Mesh>>, mut mood: ResMut<Mood>) {
    *mood = Mood::Dusk;
    outside(&mut commands, &kit, &mut meshes, Mood::Dusk, Here);
    commands.spawn((Here, Walker, figure(&kit, "explorer", "walk", Transform::from_xyz(4.0, 0.0, 34.0).with_rotation(Quat::from_rotation_y(PI)))));
    torch_for(&mut commands, &kit, false);
}
const ARRIVAL: f32 = 19.0;
fn arrival(time: Res<Time>, mut reel: ResMut<Reel>, mut shot: ResMut<Shot>, hero: Single<(&mut Transform, &mut Figure), With<Walker>>, pad: Res<Pad>, mut fade: ResMut<Fade>, mut say: ResMut<Say>, mut hear: MessageWriter<Hear>) {
    let was = reel.0;
    reel.0 += time.delta_secs();
    let t = reel.0;
    film(
        &[
            Take { from: 0.0, to: 6.5, eye: [v(13.0, 7.5, 47.0), v(7.0, 5.0, 42.0)], see: [v(0.0, 13.0, -10.0), v(0.5, 9.0, 0.0)], wide: 50.0 },
            Take { from: 6.5, to: 12.0, eye: [v(-4.2, 0.9, 13.5), v(-3.4, 1.1, 11.5)], see: [v(1.6, 1.6, 20.5), v(0.4, 1.7, 11.0)], wide: 44.0 },
            Take { from: 12.0, to: ARRIVAL, eye: [v(1.6, 1.7, 15.5), v(0.5, 2.2, 10.5)], see: [v(0.0, 3.6, 0.0), v(0.0, 2.6, -2.0)], wide: 54.0 },
        ],
        t,
        &mut shot,
    );
    let (mut at, mut f) = hero.into_inner();
    walk_to(&mut at, &mut f, &[(0.0, Vec2::new(4.0, 36.0)), (6.5, Vec2::new(2.0, 24.0)), (12.0, Vec2::new(0.1, 13.5)), (13.8, Vec2::new(0.1, 13.5)), (ARRIVAL, Vec2::new(0.0, 4.2))], t, &ground);
    let mut line = |from: f32, text: &str| {
        if was < from && t >= from {
            say.tell(text, 5.0);
        }
    };
    line(0.4, "Far out in the desert stands a pyramid that is on no map.");
    line(6.6, "They say it is hollow, and that somebody still lives in it.");
    line(12.2, "One torch. One way in.");
    if was < 12.4 && t >= 12.4 {
        hear.write(Hear::new("gong", 0.5));
    }
    if (t > ARRIVAL - 0.6 || (t > 0.6 && (pad.ok || pad.click || pad.back))) && !fade.going() {
        fade.to(Stage::Maze);
    }
}

// ---- a room ---------------------------------------------------------------------------------------------------------------

/// A chamber for films, relic games and the gallery: 11 by 9 metres, its middle at the origin and at `z`.
pub fn chamber(commands: &mut Commands, kit: &Kit, meshes: &mut Assets<Mesh>, z: f32) {
    let (w, d, h) = (5.6, 4.6, 4.4);
    let each = 1.0 / 3.2;
    let ao = move |p: Vec3, _: Vec3| {
        let edge = |a: f32| (a / 0.8).clamp(0.0, 1.0) * 0.55 + 0.45;
        let (x, zz) = (w - p.x.abs(), d - (p.z - z).abs());
        let c = if p.y < 0.01 || p.y > h - 0.01 { edge(x.min(zz)) } else { edge(p.y) * edge(h - p.y) * edge(x.max(zz)) };
        grime(p, c)
    };
    let mut put = |kind: Stone, make: &dyn Fn(&mut Shape)| {
        let mut s = Shape::default();
        make(&mut s);
        commands.spawn((Here, Mesh3d(meshes.add(s.mesh())), MeshMaterial3d(kit.stone[&kind].clone()), Transform::default()));
    };
    let full = Vec2::splat(each);
    put(Stone::Floor, &|s| s.face(v(-w, 0.0, z + d), Vec3::X * w * 2.0, Vec3::NEG_Z * d * 2.0, (18, 14), (Vec2::ZERO, full), &ao));
    put(Stone::Ceiling, &|s| s.face(v(-w, h, z - d), Vec3::X * w * 2.0, Vec3::Z * d * 2.0, (12, 10), (Vec2::ZERO, full), &ao));
    let tall = Vec2::new(each, 1.0 / 3.6);
    put(Stone::Glyphs, &|s| s.face(v(-w, 0.0, z - d), Vec3::X * w * 2.0, Vec3::Y * 3.6, (18, 9), (Vec2::new(0.0, 1.0), tall), &ao));
    put(Stone::Wall, &|s| {
        s.face(v(-w, 0.0, z + d), Vec3::NEG_Z * d * 2.0, Vec3::Y * 3.6, (14, 9), (Vec2::new(0.0, 1.0), full), &ao);
        s.face(v(w, 0.0, z - d), Vec3::Z * d * 2.0, Vec3::Y * 3.6, (14, 9), (Vec2::new(0.3, 1.0), full), &ao);
        s.face(v(w, 0.0, z + d), Vec3::NEG_X * w * 2.0, Vec3::Y * 3.6, (14, 9), (Vec2::new(0.6, 1.0), full), &ao);
    });
    put(Stone::Trim, &|s| {
        let up = Vec3::Y * 0.8;
        let uv = (Vec2::new(0.0, 1.0), Vec2::new(each, 1.0 / 0.8));
        s.face(v(-w, 3.6, z - d), Vec3::X * w * 2.0, up, (12, 2), uv, &ao);
        s.face(v(-w, 3.6, z + d), Vec3::NEG_Z * d * 2.0, up, (12, 2), uv, &ao);
        s.face(v(w, 3.6, z - d), Vec3::Z * d * 2.0, up, (12, 2), uv, &ao);
    });
    for (x, zz) in [(-3.6, -3.0), (3.6, -3.0), (-3.6, 1.6), (3.6, 1.6)] {
        commands.spawn((Here, prop(kit, "pillar", Transform::from_xyz(x, 0.0, z + zz).with_scale(v(1.0, h / HIGH, 1.0)))));
    }
    for (i, x) in [-2.5f32, 2.5].into_iter().enumerate() {
        let at = v(x, 0.0, z - 2.9);
        commands.spawn((Here, prop(kit, "brazier", Transform::from_translation(at))));
        commands.spawn((Here, fire(kit, at + Vec3::Y * 0.98, 1.0, i as f32 * 0.4)));
        commands.spawn((
            Here,
            PointLight { color: Color::linear_rgb(1.0, 0.52, 0.20), intensity: 330_000.0, range: 14.0, radius: 0.12, shadow_maps_enabled: i == 0, ..default() },
            Transform::from_translation(at + Vec3::Y * 1.8 + Vec3::Z * 0.3),
        ));
    }
}

// ---- the mummy wakes --------------------------------------------------------------------------------------------------------

const BED: f32 = 0.36;
const WAKES: f32 = 5.2;
fn wake_set(mut commands: Commands, kit: Res<Kit>, mut meshes: ResMut<Assets<Mesh>>, mut mood: ResMut<Mood>, options: Res<Options>) {
    *mood = Mood::Tomb(2);
    chamber(&mut commands, &kit, &mut meshes, 0.0);
    let turn = Quat::from_rotation_y(0.0);
    commands.spawn((Here, prop(&kit, "sarcophagus", Transform::from_rotation(turn))));
    commands.spawn((Here, Lid, prop(&kit, "sarcophagus_lid", Transform::from_xyz(0.0, 0.95, 0.0))));
    commands.spawn((Here, Friend, figure(&kit, "mummy", "lie", Transform::from_xyz(0.0, BED, 0.0))));
    commands.spawn((Here, Walker, figure(&kit, "explorer", "walk", Transform::from_xyz(1.0, 0.0, 4.3).with_rotation(Quat::from_rotation_y(PI)))));
    commands.spawn((Here, Gate, prop(&kit, "seal_door", Transform::from_xyz(-5.45, 0.0, 0.0).with_rotation(Quat::from_rotation_y(FRAC_PI_2)))));
    for x in [-1.0f32, 1.0] {
        commands.spawn((Here, prop(&kit, "anubis", Transform::from_xyz(x * 4.4, 0.0, -3.6).with_rotation(Quat::from_rotation_y(-x * 0.5)))));
    }
    torch_for(&mut commands, &kit, options.quality > 1);
}
fn wake(
    time: Res<Time>,
    mut reel: ResMut<Reel>,
    mut shot: ResMut<Shot>,
    kit: Res<Kit>,
    hero: Single<(&mut Transform, &mut Figure), (With<Walker>, Without<Friend>)>,
    friend: Single<(&mut Transform, &mut Figure), With<Friend>>,
    lid: Single<&mut Transform, (With<Lid>, Without<Friend>, Without<Walker>, Without<Gate>)>,
    pad: Res<Pad>,
    mut fade: ResMut<Fade>,
    mut say: ResMut<Say>,
    mut hear: MessageWriter<Hear>,
    mut fly: MessageWriter<Fly>,
) {
    let was = reel.0;
    reel.0 += time.delta_secs();
    let t = reel.0;
    let at = |when: f32| was < when && t >= when;
    let up = kit.seconds("mummy", "rise");
    let stood = WAKES + up;
    let end = stood + 8.4;
    film(
        &[
            Take { from: 0.0, to: 2.6, eye: [v(3.4, 2.7, 3.7), v(2.5, 2.1, 3.0)], see: [v(0.0, 0.8, 0.0), v(0.0, 0.9, 0.0)], wide: 52.0 },
            Take { from: 2.6, to: WAKES, eye: [v(-2.3, 1.7, 2.0), v(-1.7, 1.9, 1.8)], see: [v(0.1, 0.9, 0.0), v(0.0, 0.8, 0.1)], wide: 46.0 },
            Take { from: WAKES, to: stood + 0.4, eye: [v(1.7, 1.6, 2.7), v(1.3, 1.7, 3.0)], see: [v(0.0, 0.9, 0.0), v(0.0, 1.5, 0.0)], wide: 46.0 },
            Take { from: stood + 0.4, to: stood + 4.6, eye: [v(-2.6, 1.7, 3.4), v(-2.2, 1.7, 3.3)], see: [v(0.7, 1.3, 0.6), v(0.6, 1.2, 0.7)], wide: 44.0 },
            Take { from: stood + 4.6, to: end, eye: [v(4.0, 2.6, 2.4), v(3.4, 2.3, 2.4)], see: [v(-1.0, 1.2, 0.3), v(-3.0, 1.2, 0.2)], wide: 54.0 },
        ],
        t,
        &mut shot,
    );
    // The lid slides off to the left and stands leaning there.
    let mut lid = lid.into_inner();
    let s = ((t - 2.8) / 2.0).clamp(0.0, 1.0);
    let s = s * s * (3.0 - 2.0 * s);
    let tip = ((s - 0.55) / 0.45).clamp(0.0, 1.0);
    lid.translation = v(-1.18 * s, 0.95 - 0.42 * tip, 0.0);
    lid.rotation = Quat::from_rotation_z(tip * 0.95);
    if at(2.8) {
        hear.write(Hear::new("door", 0.9));
    }
    if at(4.8) {
        hear.write(Hear::new("crash", 0.6));
        shot.shake = 0.08;
        fly.write(Fly(Burst::Dust, v(-1.4, 0.2, 0.0), 14, 1.5));
    }
    let (mut m, mut mf) = friend.into_inner();
    let (mut h, mut hf) = hero.into_inner();
    let flat = |_: Vec2| 0.0;
    let gate = Vec2::new(-4.8, 0.2);
    walk_to(&mut h, &mut hf, &[(0.0, Vec2::new(1.4, 4.2)), (2.0, Vec2::new(1.45, 1.4)), (stood + 5.4, Vec2::new(1.45, 1.4)), (stood + 6.0, Vec2::new(0.3, 2.0)), (end, gate)], t, &flat);
    if t > 2.0 && t < stood + 5.4 {
        let to = Vec2::new(m.translation.x - h.translation.x, m.translation.z - h.translation.z);
        h.rotation = h.rotation.slerp(Quat::from_rotation_y(to.x.atan2(to.y)), 0.1);
    }
    if at(WAKES) {
        mf.end_in("rise");
        hear.write(Hear::new("mummy_1", 0.9));
        fly.write(Fly(Burst::Dust, v(0.0, 0.7, 0.0), 10, 0.8));
    }
    if at(stood) {
        mf.free();
        mf.go("idle", 1.0);
    }
    if at(stood + 0.7) {
        mf.act("wave");
        hear.write(Hear::new("mummy_2", 0.9));
        say.tell("\"Mm-hm!\"  It has been waiting for company for four thousand years.", 4.6);
    }
    if at(stood + 3.0) {
        hf.act("swing");
    }
    if t >= stood && t < stood + 2.4 {
        let turn = Quat::from_rotation_y(0.75);
        m.rotation = m.rotation.slerp(turn, 0.06);
    }
    // Out of the box over its edge with a jump, not through it.
    let jump = ((t - stood - 2.4) / 0.7).clamp(0.0, 1.0);
    if at(stood + 2.4) {
        mf.act("jump");
        hear.write(Hear::new("jump", 0.4));
    }
    if at(stood + 3.1) {
        hear.write(Hear::new("land", 0.6));
    }
    if t >= stood + 2.4 && t < stood + 5.4 {
        let to = v(-0.15, 0.0, 1.95);
        m.translation = v(0.0, BED, 0.0).lerp(to, jump) + Vec3::Y * (jump * PI).sin() * 0.95;
    }
    if at(stood + 4.6) {
        hear.write(Hear::new("rumble", 1.0));
        say.tell("The pyramid does not want to let anybody go. Run!", 4.0);
        mf.go("scared", 1.0);
    }
    if t > stood + 4.6 {
        shot.shake = shot.shake.max(0.05);
        if (t * 5.0) as u32 != (was * 5.0) as u32 {
            fly.write(Fly(Burst::Dust, v((t * 37.0).sin() * 3.0, 3.9, (t * 23.0).cos() * 2.5), 4, 0.9));
        }
    }
    if t >= stood + 5.4 {
        walk_to(&mut m, &mut mf, &[(stood + 5.4, Vec2::new(-0.15, 1.95)), (end - 0.5, gate)], t, &flat);
    }
    if (t > end - 0.4 || (t > 0.6 && (pad.ok || pad.click || pad.back))) && !fade.going() {
        fade.to(Stage::Escape);
    }
}

// ---- dawn -------------------------------------------------------------------------------------------------------------------

fn dawn_set(mut commands: Commands, kit: Res<Kit>, mut meshes: ResMut<Assets<Mesh>>, mut mood: ResMut<Mood>, mut options: ResMut<Options>) {
    *mood = Mood::Dawn;
    options.dawn = true;
    outside(&mut commands, &kit, &mut meshes, Mood::Dawn, Here);
    commands.spawn((Here, Walker, figure(&kit, "explorer", "run", Transform::from_xyz(0.6, 0.0, 4.2))));
    commands.spawn((Here, Friend, figure(&kit, "mummy", "run", Transform::from_xyz(-0.6, 0.0, 4.2))));
    torch_for(&mut commands, &kit, false);
}
fn dawn(
    time: Res<Time>,
    mut reel: ResMut<Reel>,
    mut shot: ResMut<Shot>,
    hero: Single<(&mut Transform, &mut Figure), (With<Walker>, Without<Friend>)>,
    friend: Single<(&mut Transform, &mut Figure), With<Friend>>,
    run: Res<Run>,
    pad: Res<Pad>,
    mut fade: ResMut<Fade>,
    mut say: ResMut<Say>,
    mut hear: MessageWriter<Hear>,
    mut fly: MessageWriter<Fly>,
) {
    let was = reel.0;
    reel.0 += time.delta_secs();
    let t = reel.0;
    let at = |when: f32| was < when && t >= when;
    film(
        &[
            Take { from: 0.0, to: 4.2, eye: [v(3.6, 1.3, 14.5), v(3.0, 1.5, 16.5)], see: [v(0.0, 1.9, 3.0), v(0.0, 1.4, 12.0)], wide: 50.0 },
            Take { from: 4.2, to: 10.0, eye: [v(-2.2, 1.5, 20.5), v(-1.5, 1.5, 19.8)], see: [v(0.0, 1.35, 15.5), v(0.0, 1.45, 15.5)], wide: 44.0 },
            Take { from: 10.0, to: 24.0, eye: [v(1.6, 2.0, 21.0), v(9.0, 9.0, 44.0)], see: [v(0.0, 1.9, 14.0), v(0.0, 9.0, -6.0)], wide: 50.0 },
        ],
        t,
        &mut shot,
    );
    let (mut h, mut hf) = hero.into_inner();
    let (mut m, mut mf) = friend.into_inner();
    let stand = Vec2::new(0.75, 15.6);
    walk_to(&mut h, &mut hf, &[(0.0, Vec2::new(0.6, 4.4)), (3.2, stand)], t, &ground);
    walk_to(&mut m, &mut mf, &[(0.3, Vec2::new(-0.6, 4.4)), (3.8, Vec2::new(-0.75, 15.4))], t, &ground);
    if t > 5.6 {
        hf.go("cheer", 1.0);
        mf.go("cheer", 1.0);
    }
    if t > 3.8 {
        let toward = |a: f32, r: Quat| r.slerp(Quat::from_rotation_y(a), 0.08);
        h.rotation = toward(-0.35, h.rotation);
        m.rotation = toward(0.35, m.rotation);
    }
    if at(0.05) {
        hear.write(Hear::new("crash", 0.8));
        fly.write(Fly(Burst::Dust, v(0.0, 3.4, 1.0), 40, 3.0));
        shot.shake = 0.15;
    }
    if at(5.6) {
        hear.write(Hear::new("mummy_3", 0.9));
        fly.write(Fly(Burst::Star, v(0.0, 2.2, 15.5), 40, 2.6));
        say.big = "Free at last!".into();
        say.big_for = 4.0;
    }
    if at(10.2) {
        let (m, s) = (run.time as u32 / 60, run.time as u32 % 60);
        say.tell(format!("{m}:{s:02} in the pyramid.   Golden scarabs: {}.   Falls: {}.   The gallery is open.", run.gold, run.falls), 1e9);
    }
    if (t > 40.0 || (t > 6.5 && (pad.ok || pad.click || pad.back))) && !fade.going() {
        fade.to(Stage::Title);
    }
}

// ---- gallery ----------------------------------------------------------------------------------------------------------------

/// What the gallery shows: films, paintings, then the models.
#[derive(Resource, Default)]
pub struct Show {
    pub at: usize,
    turn: f32,
    was: Option<usize>,
}
pub const EXHIBITS: [(&str, &str); 14] = [
    ("picture:0", "Arrival at sunset"),
    ("picture:1", "Free at dawn"),
    ("explorer", "The explorer"),
    ("mummy", "The mummy, four thousand years old"),
    ("cobra", "Cobra: rears up before it strikes"),
    ("cobra_king", "The Great Cobra, guardian of the royal tomb"),
    ("scarab", "Scarab: fears burning braziers"),
    ("bat", "Bat: only startled"),
    ("scarab_gold", "Golden scarab"),
    ("seal", "Seal of the winged sun"),
    ("sarcophagus_lid", "Lid of the sarcophagus"),
    ("anubis", "Anubis on guard"),
    ("camel", "The camel has seen it all before"),
    ("relic_sunstone", "Sun stone: four in a row"),
];
#[derive(Component)]
struct Exhibit;

fn gallery_set(mut commands: Commands, kit: Res<Kit>, mut meshes: ResMut<Assets<Mesh>>, mut mood: ResMut<Mood>, mut show: ResMut<Show>) {
    *mood = Mood::Tomb(0);
    show.was = None;
    chamber(&mut commands, &kit, &mut meshes, 0.0);
    let mut stone = Shape::default();
    stone.block(v(-0.9, 0.0, -0.9), v(0.9, 0.22, 0.9), 0.05, 0.42, &|p, _| grime(p, 1.0));
    stone.block(v(-0.75, 0.2, -0.75), v(0.75, 0.42, 0.75), 0.05, 0.42, &|p, _| grime(p, 1.05));
    commands.spawn((Here, Mesh3d(meshes.add(stone.mesh())), MeshMaterial3d(kit.stone[&Stone::Limestone].clone()), Transform::default()));
    for (color, power, at) in [(Color::linear_rgb(1.0, 0.86, 0.66), 420_000.0, v(2.2, 3.4, 3.0)), (Color::linear_rgb(0.5, 0.6, 1.0), 120_000.0, v(-3.0, 2.4, 2.0))] {
        commands.spawn((Here, PointLight { color, intensity: power, range: 14.0, radius: 0.2, shadow_maps_enabled: power > 200_000.0, ..default() }, Transform::from_translation(at)));
    }
}
/// How big a model stands on its base.
fn sized(name: &str) -> f32 {
    match name {
        "explorer" | "mummy" => 0.95,
        "cobra" => 1.2,
        "cobra_king" => 0.62,
        "scarab" => 2.4,
        "bat" => 1.6,
        "scarab_gold" => 3.0,
        "seal" => 1.6,
        "sarcophagus_lid" => 0.62,
        "anubis" => 0.62,
        "camel" => 0.8,
        _ => 5.0,
    }
}
fn gallery(mut commands: Commands, time: Res<Time>, kit: Res<Kit>, pad: Res<Pad>, mut show: ResMut<Show>, old: Query<Entity, With<Exhibit>>, mut there: Query<&mut Transform, With<Exhibit>>, mut shot: ResMut<Shot>, mut fade: ResMut<Fade>, mut hear: MessageWriter<Hear>) {
    show.turn += time.delta_secs() * 0.6;
    let n = EXHIBITS.len();
    let step = if pad.step.x != 0 { pad.step.x } else if pad.click { if pad.cursor.x < 0.5 { -1 } else { 1 } } else { i32::from(pad.ok && !pad.click) };
    if step != 0 {
        show.at = (show.at + n).wrapping_add_signed(step as isize) % n;
        hear.write(Hear::new("click", 0.5));
    }
    if pad.back {
        fade.to(Stage::Title);
    }
    (shot.from, shot.to, shot.wide) = (v(0.0, 1.75, 4.1), v(0.0, 1.25, 0.0), 42.0);
    for mut at in &mut there {
        at.rotation = Quat::from_rotation_y(show.turn % TAU);
    }
    if show.was == Some(show.at) {
        return;
    }
    show.was = Some(show.at);
    show.turn = 0.35;
    for e in &old {
        commands.entity(e).despawn();
    }
    let name = EXHIBITS[show.at].0;
    let Some(&name) = MODELS.iter().find(|m| **m == name) else { return };
    let lift = match name {
        "bat" => 1.3,
        "seal" => 0.62,
        "scarab_gold" => 0.55,
        "relic_sunstone" => 0.6,
        _ => 0.0,
    };
    let at = Transform::from_xyz(0.0, 0.42 + lift, 0.0).with_scale(Vec3::splat(sized(name)));
    let base = if name == "bat" { "fly" } else { "idle" };
    commands.spawn((Here, Exhibit, figure(&kit, name, base, at)));
}

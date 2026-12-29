//! The way out: a long gallery that falls to pieces, with a boulder behind.

use crate::{
    Fade, Here, Say, Stage,
    dice::Dice,
    hero::torch_for,
    kit::{Figure, Kit, Stone, figure, plain, prop},
    look::{Burst, Fly, Mood, Shot, fire},
    pad::Pad,
    save::Options,
    shape::Shape,
    sound::Hear,
    tomb::{Item, Run, grime, spawn_item},
};
use bevy::prelude::*;
use std::f32::consts::PI;

/// Half the width of the gallery, and its height.
const HALF: f32 = 3.5;
const TALL: f32 = 5.4;
pub const LONG: f32 = 285.0;
const SPEED: f32 = 7.6;
const JUMP: f32 = 5.4;
const FALLS: f32 = 13.0;
const BIG: f32 = 2.3;

#[derive(Clone, Copy, PartialEq, Debug)]
pub enum Bar {
    /// A hole from x to x, so long.
    Pit(f32, f32, f32),
    /// A pillar across: jump.
    Pillar,
    /// A heap at x: go round.
    Heap(f32),
}
/// What lies where, by metres from the start.
pub fn course(seed: u64) -> Vec<(f32, Bar)> {
    let mut dice = Dice::new(seed);
    let mut list = Vec::new();
    let mut at = 26.0;
    let mut last = 9;
    while at < LONG - 24.0 {
        let hard = at / LONG;
        let mut what = dice.below(5);
        if what == last {
            what = (what + 1) % 5;
        }
        last = what;
        let long = 2.0 + 1.0 * hard;
        let side = if dice.chance(0.5) { 1.0 } else { -1.0 };
        match what {
            0 => list.push((at, Bar::Pit(-HALF, HALF, long))),
            1 => list.push((at, Bar::Pit(if side > 0.0 { -0.4 } else { -HALF }, if side > 0.0 { HALF } else { 0.4 }, 5.5))),
            2 => list.push((at, Bar::Pillar)),
            3 => {
                list.push((at, Bar::Heap(side * 2.1)));
                list.push((at, Bar::Heap(side * 0.6)));
            }
            _ => {
                list.push((at, Bar::Heap(side * 2.4)));
                list.push((at + 5.5, Bar::Heap(-side * 1.9)));
            }
        }
        at += dice.between(13.0, 16.0) - 2.0 * hard + if what == 4 { 5.5 } else { 0.0 };
    }
    list
}
/// The floor is missing there.
fn hole(course: &[(f32, Bar)], x: f32, z: f32, spare: f32) -> bool {
    course.iter().any(|&(at, b)| matches!(b, Bar::Pit(a, b, long) if z > at + spare && z < at + long - spare && x > a - 0.01 + spare && x < b + 0.01 - spare))
}

#[derive(Resource)]
pub struct Flight {
    pub course: Vec<(f32, Bar)>,
    /// Metres run, metres to the right, metres up.
    pub z: f32,
    pub x: f32,
    pub y: f32,
    up: f32,
    pace: f32,
    /// Metres between the boulder and the player.
    pub gap: f32,
    stumble: f32,
    hit: Option<usize>,
    /// Seconds down, 0 is on the way.
    lost: f32,
    sinks: bool,
    since: f32,
    mate: Vec3,
    mate_up: f32,
    walked: f32,
    roars: f32,
}
#[derive(Component)]
struct Runner;
#[derive(Component)]
struct Mate;
#[derive(Component)]
struct Boulder;

pub struct EscapePlugin;
impl Plugin for EscapePlugin {
    fn build(&self, app: &mut App) {
        app.add_systems(OnEnter(Stage::Escape), build)
            .add_systems(Update, (run, others, coins).chain().run_if(in_state(Stage::Escape)).run_if(crate::running));
    }
}

fn build(mut commands: Commands, kit: Res<Kit>, run: Res<Run>, mut meshes: ResMut<Assets<Mesh>>, mut paints: ResMut<Assets<StandardMaterial>>, mut mood: ResMut<Mood>, mut say: ResMut<Say>, options: Res<Options>) {
    *mood = Mood::Tomb(2);
    let course = course(run.seed ^ 77);
    let each = 1.0 / 3.2;
    const PART: f32 = 15.0;
    let mut dice = Dice::new(run.seed ^ 99);
    let ao = |p: Vec3, _: Vec3| {
        let side = ((HALF - p.x.abs()) / 0.8).clamp(0.0, 1.0);
        let c = (0.5 + 0.5 * side) * (0.45 + 0.55 * (p.y.max(0.0) / 0.8).clamp(0.0, 1.0)).max(if p.y < 0.01 { 0.5 + 0.5 * side } else { 0.0 });
        let deep = (1.0 + p.y.min(0.0) / 2.6).clamp(0.04, 1.0);
        grime(p, c * deep)
    };
    for i in -2..(LONG / PART) as i32 + 1 {
        let (z0, z1) = (i as f32 * PART, (i + 1) as f32 * PART);
        let mut walls = Shape::default();
        let mut trim = Shape::default();
        let mut lid = Shape::default();
        let mut floor = Shape::default();
        let mut ribs = Shape::default();
        for side in [-1.0f32, 1.0] {
            // Running to -z: the left wall looks to the right.
            let from = Vec3::new(side * HALF, 0.0, if side < 0.0 { -z0 } else { -z1 });
            let along = Vec3::new(0.0, 0.0, if side < 0.0 { -PART } else { PART });
            let uv = Vec2::new(i as f32 * 0.31 + side, 1.0);
            walls.face(from, along, Vec3::Y * (TALL - 0.7), (20, 10), (uv, Vec2::splat(each)), &ao);
            trim.face(from + Vec3::Y * (TALL - 0.7), along, Vec3::Y * 0.7, (20, 2), (Vec2::new(0.0, 1.0), Vec2::new(each, 1.0 / 0.7)), &|p, _| grime(p, 0.8));
            for k in 0..3 {
                let z = -(z0 + 2.5 + 5.0 * k as f32);
                let x = side * HALF;
                ribs.block(Vec3::new(x - 0.3, -0.1, z - 0.4), Vec3::new(x + 0.3, TALL, z + 0.4), 0.06, 0.42, &ao);
                ribs.block(Vec3::new(x - 0.4, -0.1, z - 0.5), Vec3::new(x + 0.4, 0.4, z + 0.5), 0.06, 0.42, &ao);
                ribs.block(Vec3::new(x - 0.42, TALL - 0.95, z - 0.52), Vec3::new(x + 0.42, TALL - 0.6, z + 0.52), 0.06, 0.42, &ao);
            }
        }
        for k in 0..3 {
            let z = -(z0 + 2.5 + 5.0 * k as f32);
            ribs.block(Vec3::new(-HALF, TALL - 0.5, z - 0.35), Vec3::new(HALF, TALL + 0.1, z + 0.35), 0.06, 0.42, &|p, _| grime(p, 0.75));
        }
        lid.face(Vec3::new(-HALF, TALL, -z1), Vec3::X * HALF * 2.0, Vec3::Z * PART, (6, 12), (Vec2::ZERO, Vec2::splat(each)), &|p, _| grime(p, 0.75));
        // The floor in strips between the holes.
        let mut cuts = vec![z0, z1];
        for &(at, b) in &course {
            if let Bar::Pit(_, _, long) = b {
                cuts.extend([at, at + long].into_iter().filter(|c| *c > z0 && *c < z1));
            }
        }
        cuts.sort_by(f32::total_cmp);
        for c in cuts.windows(2) {
            let (a, b) = (c[0], c[1]);
            let inside = course.iter().find_map(|&(at, bar)| match bar {
                Bar::Pit(l, r, long) if (a + b) / 2.0 > at && (a + b) / 2.0 < at + long => Some((l, r)),
                _ => None,
            });
            let strips = match inside {
                None => vec![(-HALF, HALF)],
                Some((l, r)) => [(-HALF, l), (r, HALF)].into_iter().filter(|s| s.1 - s.0 > 0.05).collect(),
            };
            for (l, r) in strips {
                let n = (((r - l) / 0.6) as u32 + 1, ((b - a) / 0.8) as u32 + 1);
                floor.face(Vec3::new(l, 0.0, -a), Vec3::X * (r - l), Vec3::NEG_Z * (b - a), n, (Vec2::new(l, -a) * each, Vec2::splat(each)), &ao);
            }
        }
        for &(at, b) in course.iter().filter(|c| c.0 >= z0 && c.0 < z1) {
            let Bar::Pit(l, r, long) = b else { continue };
            let (z, deep) = (-at, Vec3::Y * 5.0);
            let low = |x: f32, z: f32| Vec3::new(x, -5.0, z);
            let mut side = |from: Vec3, along: Vec3| walls.face(from, along, deep, (6, 6), (Vec2::ZERO, Vec2::splat(each)), &ao);
            side(low(r, z), Vec3::X * (l - r));
            side(low(l, z - long), Vec3::X * (r - l));
            side(low(l, z), Vec3::NEG_Z * long);
            side(low(r, z - long), Vec3::Z * long);
        }
        let mut put = |s: Shape, stone: Stone| {
            commands.spawn((Here, Mesh3d(meshes.add(s.mesh())), MeshMaterial3d(kit.stone[&stone].clone()), Transform::default()));
        };
        put(walls, if i % 3 == 1 { Stone::Glyphs } else { Stone::Wall });
        put(trim, Stone::Trim);
        put(lid, Stone::Ceiling);
        put(floor, Stone::Floor);
        put(ribs, Stone::Limestone);
        // Fires along the walls; one light for each part is enough.
        let side = if i % 2 == 0 { 1.0f32 } else { -1.0 };
        let at = Vec3::new(side * (HALF - 0.02), 1.9, -(z0 + 5.0));
        commands.spawn((Here, prop(&kit, "sconce", Transform::from_translation(at).with_rotation(Quat::from_rotation_y(-side * PI / 2.0)))));
        let cup = at + Vec3::new(-side * 0.35, 0.32, 0.0);
        commands.spawn((Here, fire(&kit, cup, 0.7, dice.unit())));
        commands.spawn((
            Here,
            PointLight { color: Color::linear_rgb(1.0, 0.56, 0.25), intensity: 260_000.0, range: 13.0, radius: 0.1, shadow_maps_enabled: false, ..default() },
            Transform::from_translation(cup + Vec3::new(-side * 0.5, 0.4, 0.0)),
        ));
    }
    for (i, &(at, bar)) in course.iter().enumerate() {
        match bar {
            Bar::Pillar => {
                for x in [-2.0, 1.1] {
                    let t = Transform::from_xyz(x, -0.12, -at).with_rotation(Quat::from_rotation_y(if x > 0.0 { PI } else { 0.0 })).with_scale(Vec3::new(1.15, 0.95, 1.0));
                    commands.spawn((Here, prop(&kit, "fallen_pillar", t)));
                }
            }
            Bar::Heap(x) => {
                commands.spawn((Here, prop(&kit, "rubble", Transform::from_xyz(x, 0.0, -at).with_rotation(Quat::from_rotation_y(i as f32)).with_scale(Vec3::new(1.15, 1.5, 1.15)))));
            }
            Bar::Pit(..) => {}
        }
        if i % 3 == 1 {
            let x = match bar {
                Bar::Pit(l, r, _) => if l + r > 0.5 { -2.0 } else if l + r < -0.5 { 2.0 } else { 0.0 },
                Bar::Heap(x) => -x.signum() * 1.9,
                Bar::Pillar => 0.0,
            };
            let y = if matches!(bar, Bar::Pillar) || matches!(bar, Bar::Pit(l, r, _) if r - l > 6.0) { 1.5 } else { 0.6 };
            spawn_item(&mut commands, &kit, Item::Gold, "scarab_gold", Vec3::new(x, y, -(at + 1.2)));
        }
    }
    // Daylight at the end.
    let day = paints.add(StandardMaterial { base_color: Color::linear_rgb(2.6, 1.5, 0.62), unlit: true, fog_enabled: false, ..default() });
    commands.spawn((Here, Mesh3d(kit.card.clone()), MeshMaterial3d(day), Transform::from_xyz(0.0, TALL / 2.0, -LONG - 1.0).with_scale(Vec3::new(HALF * 2.0, TALL, 1.0)), plain()));
    for size in [9.0, 16.0] {
        commands.spawn((Here, Mesh3d(kit.card.clone()), MeshMaterial3d(kit.glow.clone()), Transform::from_xyz(0.0, TALL / 2.0, -LONG - 0.8).with_scale(Vec3::splat(size)), plain()));
    }
    commands.spawn((Here, Runner, figure(&kit, "explorer", "run", Transform::from_rotation(Quat::from_rotation_y(PI)))));
    commands.spawn((Here, Mate, figure(&kit, "mummy", "run", Transform::from_xyz(1.2, 0.0, -1.5).with_rotation(Quat::from_rotation_y(PI)))));
    commands.spawn((Here, Boulder, prop(&kit, "boulder", Transform::from_xyz(0.0, BIG, 12.0).with_scale(Vec3::splat(BIG / 1.45)))));
    torch_for(&mut commands, &kit, options.quality > 0);
    say.big = "Run!".into();
    say.big_for = 2.0;
    say.tell("Steer to the sides, jump over pits and pillars", 6.0);
    commands.insert_resource(Flight {
        course,
        z: 0.0,
        x: 0.0,
        y: 0.0,
        up: 0.0,
        pace: 1.0,
        gap: 11.0,
        stumble: 0.0,
        hit: None,
        lost: 0.0,
        sinks: false,
        since: 0.0,
        mate: Vec3::new(1.2, 0.0, 1.5),
        mate_up: 0.0,
        walked: 0.0,
        roars: 0.0,
    });
}

fn run(
    time: Res<Time>,
    pad: Res<Pad>,
    mut f: ResMut<Flight>,
    hero: Single<(&mut Transform, &mut Figure), With<Runner>>,
    mut shot: ResMut<Shot>,
    mut fade: ResMut<Fade>,
    mut say: ResMut<Say>,
    mut all: ResMut<Run>,
    mut hear: MessageWriter<Hear>,
    mut fly: MessageWriter<Fly>,
) {
    let dt = time.delta_secs().min(0.05);
    let (mut at, mut figure) = hero.into_inner();
    let f = &mut *f;
    f.since += dt;
    all.time += dt;
    if f.lost > 0.0 {
        f.lost += dt;
        if f.sinks {
            f.up -= FALLS * dt;
            f.y += f.up * dt;
        }
        if f.lost > 1.1 {
            fade.blink();
        }
        if fade.black {
            // Again from the last fire before that place.
            all.falls += 1;
            let mut z = (f.z - 14.0).max(0.0);
            while z > 0.0 && f.course.iter().any(|c| c.0 - z < 9.0 && z - c.0 < 7.0) {
                z -= 1.0;
            }
            (f.z, f.x, f.y, f.up, f.pace, f.gap, f.lost, f.stumble, f.hit, f.sinks) = (z.max(0.0), 0.0, 0.0, 0.0, 0.5, 11.0, 0.0, 0.0, None, false);
            f.mate = Vec3::new(1.2, 0.0, f.z + 1.5);
            figure.free();
            say.tell("Once more!", 2.0);
        }
    } else {
        f.stumble = (f.stumble - dt).max(0.0);
        let want = if f.stumble > 0.0 { 0.45 } else { 1.0 };
        f.pace += (want - f.pace) * (dt * 5.0).min(1.0);
        let v = SPEED * f.pace;
        f.z += v * dt;
        f.gap = (f.gap + (v - SPEED + 0.45) * dt).min(11.0);
        let mut steer = pad.go.x;
        if !pad.gamepad && !pad.driven && steer == 0.0 {
            // The mouse leads: where the arrow is, there he runs.
            let to = ((pad.cursor.x - 0.5) * 2.4).clamp(-1.0, 1.0) * (HALF - 0.6);
            steer = ((to - f.x) * 1.4).clamp(-1.0, 1.0);
        }
        f.x = (f.x + steer * 5.4 * dt).clamp(0.55 - HALF, HALF - 0.55);
        let ground = !hole(&f.course, f.x, f.z, 0.28);
        if f.y <= 0.0 && f.up <= 0.0 {
            if ground {
                (f.y, f.up) = (0.0, 0.0);
                if pad.jump && f.since > 0.3 {
                    f.up = JUMP;
                    figure.act("jump");
                    hear.write(Hear::new("jump", 0.6));
                }
            } else {
                f.lost = 0.01;
                f.sinks = true;
                figure.act("hurt");
                hear.write(Hear::new("die", 0.9));
            }
        }
        if f.y > 0.0 || f.up > 0.0 {
            f.up -= FALLS * dt;
            f.y += f.up * dt;
            if f.y <= 0.0 && ground {
                hear.write(Hear::new("land", 0.6));
                fly.write(Fly(Burst::Dust, Vec3::new(f.x, 0.1, -f.z), 4, 0.8));
            }
        }
        for (i, &(z, bar)) in f.course.iter().enumerate() {
            let near = match bar {
                Bar::Pillar => (f.z - z).abs() < 0.5 && f.y < 0.62,
                Bar::Heap(x) => (f.z - z).abs() < 0.6 && (f.x - x).abs() < 0.85 && f.y < 0.8,
                Bar::Pit(..) => false,
            };
            // Somebody who stumbles over one half of a heap does not stumble again over the other.
            if near && f.hit.is_none_or(|h| f.course[h].0 != z) {
                f.hit = Some(i);
                f.stumble = 0.65;
                figure.act("hurt");
                shot.shake = 0.15;
                hear.write(Hear::new("hurt", 0.8));
                fly.write(Fly(Burst::Dust, Vec3::new(f.x, 0.5, -f.z), 7, 1.3));
            }
        }
        if f.gap < 1.6 {
            f.lost = 0.01;
            f.sinks = false;
            figure.end_in("fall");
            hear.write(Hear::new("crash", 1.0));
            shot.shake = 0.3;
        }
        f.walked += v * dt;
        if f.walked > 1.7 && f.y == 0.0 {
            f.walked = 0.0;
            hear.write(Hear::new(["step_1", "step_2", "step_3", "step_4"][(f.z as usize) % 4], 0.35));
        }
        figure.go("run", 1.45 * f.pace.max(0.6));
        if f.z > LONG - 3.0 {
            fade.to(Stage::Dawn);
        }
    }
    at.translation = Vec3::new(f.x, f.y, -f.z);
    let lean = pad.go.x * 0.12;
    at.rotation = Quat::from_rotation_y(PI - lean);
    // The boulder comes from behind the camera and over it.
    let press = ((6.5 - f.gap) / 5.0).clamp(0.0, 1.0);
    let back = 5.0 - 2.4 * press;
    let opening = (1.0 - f.since / 1.6).clamp(0.0, 1.0);
    let ahead = Vec3::new(f.x * 0.62, 3.0 - 0.7 * press, -f.z + back);
    let t = opening * opening * (3.0 - 2.0 * opening);
    // At first one sees what is behind him.
    let round = Quat::from_rotation_y(t * 2.6);
    let middle = Vec3::new(f.x * 0.7, 1.2, -f.z);
    shot.from = if t > 0.0 { middle + round * (ahead - middle) } else { ahead };
    // Between the fires on the walls, not through them.
    shot.from.x = shot.from.x.clamp(1.4 - HALF, HALF - 1.4);
    shot.to = Vec3::new(f.x * 0.75, 1.1, -f.z - 3.5 * (1.0 - t));
    shot.wide = 62.0 + 6.0 * press;
    shot.shake = shot.shake.max(0.015 + 0.05 * press);
}

fn others(time: Res<Time>, mut f: ResMut<Flight>, mate: Single<(&mut Transform, &mut Figure), (With<Mate>, Without<Boulder>)>, rock: Single<&mut Transform, With<Boulder>>, mut hear: MessageWriter<Hear>, mut fly: MessageWriter<Fly>) {
    let dt = time.delta_secs().min(0.05);
    let (mut at, mut figure) = mate.into_inner();
    let f = &mut *f;
    // The mummy knows the way: a little ahead, on the side that is free.
    let z = f.z + 2.2;
    let mut want = if f.x > 0.3 { f.x - 1.7 } else { f.x + 1.7 };
    for &(at, bar) in &f.course {
        let d = at - f.mate.z;
        match bar {
            Bar::Heap(x) if d > -1.5 && d < 8.0 => {
                if (want - x).abs() < 1.35 {
                    want = if x > 0.0 { x - 1.7 } else { x + 1.7 };
                }
            }
            Bar::Pit(l, r, long) if d > -long - 0.5 && d < 8.0 && r - l < 6.0 => want = if l + r > 0.0 { l - 1.1 } else { r + 1.1 },
            _ => {}
        }
        let jumps = matches!(bar, Bar::Pillar) || matches!(bar, Bar::Pit(l, r, _) if r - l > 6.0);
        if jumps && d > 0.0 && d < 1.7 && f.mate.y == 0.0 {
            f.mate_up = JUMP;
            figure.act("jump");
        }
    }
    let want = want.clamp(0.6 - HALF, HALF - 0.6);
    f.mate.x += (want - f.mate.x).clamp(-6.0 * dt, 6.0 * dt);
    f.mate.z += (z - f.mate.z) * (dt * 6.0).min(1.0);
    if f.mate_up != 0.0 || f.mate.y > 0.0 {
        f.mate_up -= FALLS * dt;
        f.mate.y += f.mate_up * dt;
        if f.mate.y <= 0.0 {
            (f.mate.y, f.mate_up) = (0.0, 0.0);
        }
    }
    figure.go("run", 1.4);
    at.translation = Vec3::new(f.mate.x, f.mate.y, -f.mate.z);
    let mut rock = rock.into_inner();
    let back = Vec3::new(0.0, BIG, -(f.z - f.gap - BIG));
    let rolled = (rock.translation.z - back.z) / BIG;
    rock.rotate_x(-rolled);
    rock.translation = back;
    f.roars -= dt;
    if f.roars <= 0.0 {
        f.roars = 2.4;
        hear.write(Hear::new("boulder_loop", 0.45 + 0.4 * ((11.0 - f.gap) / 8.0).clamp(0.0, 1.0)));
    }
    // Sand comes down from the ceiling.
    if (f.since * 3.0) as u32 != ((f.since - dt) * 3.0) as u32 {
        let x = ((f.since * 12.9898).sin() * 43758.547).fract() * 3.0;
        fly.write(Fly(Burst::Dust, Vec3::new(x, 3.6, -f.z - 7.0), 3, 0.8));
    }
}

fn coins(mut commands: Commands, f: Res<Flight>, all: Query<(Entity, &Transform), With<Item>>, mut run: ResMut<Run>, mut hear: MessageWriter<Hear>, mut fly: MessageWriter<Fly>) {
    let at = Vec3::new(f.x, f.y + 0.7, -f.z);
    for (e, p) in &all {
        if p.translation.distance(at) < 1.1 {
            commands.entity(e).try_despawn();
            run.gold += 1;
            hear.write(Hear::new("coin", 0.8));
            fly.write(Fly(Burst::Star, p.translation, 10, 1.2));
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    /// Somebody who looks ahead comes through every gallery: tried in steps, sideways as fast as he runs.
    #[test]
    fn there_is_always_a_way() {
        for seed in 0..200 {
            let c = course(seed);
            assert!(c.len() > 12);
            // Places across that can be reached, in steps of 0.2 m.
            let xs: Vec<f32> = (0..30).map(|i| (i as f32 - 14.5) * 0.2).collect();
            let mut can = vec![true; xs.len()];
            let mut air = 0;
            let mut z = 0.0;
            while z < LONG {
                z += 0.2;
                // A jump carries 6 m; at every hole or pillar across the whole gallery one is used, and there has to be room to land.
                let across = c.iter().any(|&(at, b)| match b {
                    Bar::Pillar => (z - at).abs() < 0.6,
                    Bar::Pit(l, r, long) => r - l > 6.0 && z > at && z < at + long,
                    Bar::Heap(_) => false,
                });
                air = if across { air + 1 } else { 0 };
                assert!(f32::from(air as u8) * 0.2 < 3.6, "seed {seed} at {z}");
                let free = |x: f32| !c.iter().any(|&(at, b)| match b {
                    Bar::Heap(h) => (z - at).abs() < 0.7 && (x - h).abs() < 0.9,
                    Bar::Pit(l, r, long) => r - l < 6.0 && z > at && z < at + long && x > l && x < r,
                    Bar::Pillar => false,
                });
                // 5.4 m/s sideways at 7.6 m/s ahead, rounded down.
                can = (0..xs.len()).map(|i| free(xs[i]) && ((i.saturating_sub(1)..=(i + 1).min(xs.len() - 1)).any(|j| can[j]))).collect();
                assert!(can.contains(&true), "seed {seed} at {z}");
            }
        }
    }
}

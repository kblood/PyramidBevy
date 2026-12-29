//! The explorer: walking, the torch, being hurt, and the camera over the shoulder.

use crate::{
    Here, Say, Stage,
    beasts::Beast,
    kit::{Figure, Kit, figure},
    look::{Burst, Fly, Shot, fire, flicker},
    pad::Pad,
    save::Options,
    sound::Hear,
    tomb::{HEARTS, Item, Jar, Run, Tomb, spawn_item},
};
use bevy::prelude::*;
use std::f32::consts::{PI, TAU};

#[derive(Component)]
pub struct Explorer {
    pub at: Vec2,
    speed: Vec2,
    pub yaw: f32,
    /// How much fire is left, 0 to 1.
    pub torch: f32,
    /// Seconds: nothing can hurt.
    pub safe: f32,
    pub cheer: f32,
    /// Seconds since the last heart was lost; 0 is alive.
    pub dead: f32,
    /// Seconds since the torch was swung, and whether it has hit already.
    swing: Option<(f32, bool)>,
    walked: f32,
}
/// Something hurts whoever stands there, from here.
#[derive(Message)]
pub struct Hurt(pub Vec2);

#[derive(Resource)]
pub struct Orbit {
    pub yaw: f32,
    pub pitch: f32,
    far: f32,
    idle: f32,
}
/// The flame on the torch and its light.
#[derive(Component)]
pub struct TorchFire;
#[derive(Component)]
/// The second one, close by and weak, shows the back of who carries the torch.
pub struct TorchLight {
    fill: bool,
}

pub const RUN: f32 = 4.3;
/// Seconds that a torch burns.
const BURNS: f32 = 100.0;
const SWING: f32 = 0.45;
const HITS: f32 = 0.16;
/// From the bone of the torch to where it burns.
pub const CUP: Vec3 = Vec3::new(0.0, 0.50, 0.0);

pub fn forward(yaw: f32) -> Vec2 {
    Vec2::new(yaw.sin(), yaw.cos())
}
pub fn turn(from: f32, to: f32) -> f32 {
    (to - from + PI).rem_euclid(TAU) - PI
}

pub struct HeroPlugin;
impl Plugin for HeroPlugin {
    fn build(&self, app: &mut App) {
        app.add_message::<Hurt>()
            .insert_resource(Orbit { yaw: PI, pitch: 0.25, far: 3.0, idle: 0.0 })
            .add_systems(
                Update,
                ((walk, hit, hurt, dead).chain(), burn).run_if(in_state(Stage::Maze)).run_if(crate::running),
            )
            .add_systems(PostUpdate, (camera.run_if(in_state(Stage::Maze)), torch).chain().before(TransformSystems::Propagate).before(crate::look::LookSet));
    }
}

pub fn enter(commands: &mut Commands, kit: &Kit, at: Vec2, options: &Options) {
    let hero = Explorer { at, speed: Vec2::ZERO, yaw: PI, torch: 1.0, safe: 1.0, cheer: 0.0, dead: 0.0, swing: None, walked: 0.0 };
    commands.spawn((Here, hero, figure(kit, "explorer", "idle", Transform::from_xyz(at.x, 0.0, at.y).with_rotation(Quat::from_rotation_y(PI)))));
    commands.insert_resource(Orbit { yaw: PI, pitch: 0.22, far: 2.0, idle: 0.0 });
    torch_for(commands, kit, options.quality > 0 || cfg!(not(target_family = "wasm")));
}
/// A flame and a light that follow the torch of whoever carries one.
pub fn torch_for(commands: &mut Commands, kit: &Kit, shadow_maps_enabled: bool) {
    commands.spawn((Here, TorchFire, fire(kit, Vec3::ZERO, 0.001, 0.3)));
    commands.spawn((
        Here,
        TorchLight { fill: true },
        PointLight { color: Color::linear_rgb(1.0, 0.66, 0.42), intensity: 0.0, range: 4.5, radius: 0.3, shadow_maps_enabled: false, ..default() },
        Transform::default(),
    ));
    commands.spawn((
        Here,
        TorchLight { fill: false },
        PointLight { color: Color::linear_rgb(1.0, 0.60, 0.29), intensity: 0.0, range: 15.0, radius: 0.08, shadow_maps_enabled, shadow_depth_bias: 0.06, ..default() },
        Transform::default(),
    ));
}

fn walk(
    time: Res<Time>,
    pad: Res<Pad>,
    orbit: Res<Orbit>,
    tomb: Res<Tomb>,
    hero: Single<(&mut Explorer, &mut Transform, &mut Figure)>,
    mut hear: MessageWriter<Hear>,
    altar: Res<crate::altar::Use>,
) {
    let (mut h, mut at, mut f) = hero.into_inner();
    let dt = time.delta_secs().min(0.05);
    h.safe = (h.safe - dt).max(0.0);
    h.cheer = (h.cheer - dt).max(0.0);
    let alive = h.dead == 0.0;
    let ahead = forward(orbit.yaw);
    let right = Vec2::new(-ahead.y, ahead.x);
    let wish = if alive && h.cheer == 0.0 { (ahead * pad.go.y + right * pad.go.x) * RUN } else { Vec2::ZERO };
    let ease = if wish == Vec2::ZERO { 13.0 } else { 9.0 };
    let speed = h.speed;
    h.speed += (wish - speed) * (dt * ease).min(1.0);
    let to = tomb.push(h.at + h.speed * dt, 0.42);
    let went = to.distance(h.at);
    h.at = to;
    if wish.length() > 0.3 {
        let way = turn(h.yaw, wish.x.atan2(wish.y));
        h.yaw += way * (dt * 11.0).min(1.0);
    }
    if alive && pad.swing && h.swing.is_none() && !altar.0 {
        h.swing = Some((0.0, false));
        // One strikes where one looks.
        if pad.go.length() < 0.3 {
            h.yaw += turn(h.yaw, orbit.yaw);
        }
        f.act("swing");
        hear.write(Hear::new("swing", 0.7));
    }
    let v = went / dt.max(1e-4);
    if h.cheer > 0.0 {
        f.go("cheer", 1.0);
    } else if v > 2.6 {
        f.go("run", v / 4.6);
    } else if v > 0.35 {
        f.go("walk", v / 1.8);
    } else {
        f.go("idle", 1.0);
    }
    h.walked += went;
    if h.walked > 1.45 {
        h.walked = 0.0;
        let which = ["step_1", "step_2", "step_3", "step_4"][(time.elapsed_secs() * 7.0) as usize % 4];
        hear.write(Hear::new(which, 0.28));
    }
    at.translation = Vec3::new(h.at.x, 0.0, h.at.y);
    at.rotation = Quat::from_rotation_y(h.yaw);
}

/// The torch comes round.
fn hit(
    mut commands: Commands,
    time: Res<Time>,
    kit: Res<Kit>,
    mut hero: Single<&mut Explorer>,
    mut beasts: Query<(&mut Beast, &mut Figure)>,
    jars: Query<(Entity, &Transform), With<Jar>>,
    mut tomb: ResMut<Tomb>,
    mut shot: ResMut<Shot>,
    mut fly: MessageWriter<Fly>,
    mut hear: MessageWriter<Hear>,
) {
    let Some((since, done)) = hero.swing else { return };
    let since = since + time.delta_secs();
    hero.swing = (since < SWING).then_some((since, done || since >= HITS));
    if done || since < HITS {
        return;
    }
    let ahead = forward(hero.yaw);
    let reaches = |at: Vec2, far: f32| {
        let to = at - hero.at;
        to.length() < far && (to.length() < 0.8 || to.normalize().dot(ahead) > 0.15) && tomb.maze.sees(hero.at, at)
    };
    for (mut b, mut f) in &mut beasts {
        if b.life > 0 && reaches(b.at, 2.15 + b.kind.wide()) {
            let from = hero.at;
            let felt = b.struck(from, &mut f);
            let up = Vec3::new(b.at.x, 0.7, b.at.y);
            fly.write(Fly(Burst::Spark, up, if felt { 18 } else { 5 }, 2.2));
            hear.write(Hear::at(if !felt { "reject" } else if b.life <= 0 { b.kind.dies() } else { "hit" }, 0.9, b.at));
            shot.shake = shot.shake.max(0.05);
        }
    }
    let broken: Vec<_> = jars.iter().filter(|j| reaches(Vec2::new(j.1.translation.x, j.1.translation.z), 1.75)).map(|j| (j.0, j.1.translation)).collect();
    for (e, at) in broken {
        commands.entity(e).despawn();
        fly.write(Fly(Burst::Clay, at + Vec3::Y * 0.4, 11, 1.9));
        fly.write(Fly(Burst::Dust, at + Vec3::Y * 0.3, 4, 0.9));
        hear.write(Hear::at("jar", 0.8, Vec2::new(at.x, at.z)));
        if tomb.dice.chance(0.3) {
            spawn_item(&mut commands, &kit, Item::Heart, "heart", Vec3::new(at.x, 0.6, at.z));
        }
    }
}

fn hurt(
    mut hits: MessageReader<Hurt>,
    hero: Single<(&mut Explorer, &mut Figure)>,
    mut run: ResMut<Run>,
    mut shot: ResMut<Shot>,
    mut hear: MessageWriter<Hear>,
    mut fly: MessageWriter<Fly>,
    tomb: Res<Tomb>,
) {
    let (mut h, mut f) = hero.into_inner();
    for Hurt(from) in hits.read() {
        if h.safe > 0.0 || h.dead > 0.0 || tomb.open && h.at.y < 0.0 {
            continue;
        }
        run.hearts -= 1;
        h.safe = 1.4;
        h.speed = (h.at - *from).normalize_or(Vec2::Y) * 5.5;
        shot.shake = 0.12;
        fly.write(Fly(Burst::Spark, Vec3::new(h.at.x, 1.0, h.at.y), 8, 1.4));
        if run.hearts > 0 {
            f.act("hurt");
            hear.write(Hear::new("hurt", 0.9));
        } else {
            h.dead = 0.01;
            f.end_in("fall");
            hear.write(Hear::new("die", 1.0));
        }
    }
}

/// Down: it gets dark, and one wakes up at the last fire.
fn dead(
    time: Res<Time>,
    hero: Single<(&mut Explorer, &mut Figure)>,
    mut beasts: Query<&mut Beast>,
    mut fade: ResMut<crate::Fade>,
    mut run: ResMut<Run>,
    mut orbit: ResMut<Orbit>,
    tomb: Res<Tomb>,
    mut say: ResMut<Say>,
) {
    let (mut h, mut f) = hero.into_inner();
    if h.dead == 0.0 {
        return;
    }
    h.dead += time.delta_secs();
    if h.dead > 1.9 && !fade.going() {
        fade.blink();
    }
    if fade.black {
        run.hearts = HEARTS;
        run.falls += 1;
        (h.dead, h.safe, h.torch, h.speed, h.at) = (0.0, 2.5, 1.0, Vec2::ZERO, tomb.back);
        f.free();
        orbit.far = 1.5;
        for mut b in &mut beasts {
            b.home();
        }
        say.tell("The fire has brought you back", 4.0);
    }
}

fn burn(time: Res<Time>, mut hero: Single<&mut Explorer>, mut say: ResMut<Say>, mut hear: MessageWriter<Hear>, altar: Res<crate::altar::Use>) {
    if altar.0 || hero.dead > 0.0 {
        return;
    }
    let was = hero.torch;
    hero.torch = (was - time.delta_secs() / BURNS).max(0.0);
    if was > 0.25 && hero.torch <= 0.25 {
        say.tell("The torch burns low. Find a brazier!", 5.0);
    }
    if was > 0.0 && hero.torch == 0.0 {
        say.tell("The torch is out! A burning brazier lights it again.", 7.0);
        hear.write(Hear::new("hiss", 0.4));
    }
}

fn camera(time: Res<Time>, pad: Res<Pad>, mut orbit: ResMut<Orbit>, hero: Single<&Explorer>, tomb: Option<Res<Tomb>>, mut shot: ResMut<Shot>, altar: Res<crate::altar::Use>, halt: Res<crate::Halt>) {
    let Some(tomb) = tomb else { return };
    if altar.0 {
        return;
    }
    let dt = time.delta_secs().min(0.05);
    if !halt.0 {
        orbit.yaw -= pad.look.x;
        orbit.pitch = (orbit.pitch - pad.look.y).clamp(-0.35, 0.95);
    }
    orbit.idle = if pad.look.length() > 0.0005 { 0.0 } else { orbit.idle + dt };
    // Whoever does not turn the camera is followed by it.
    if orbit.idle > 0.9 && pad.go.length() > 0.3 {
        let way = turn(orbit.yaw, hero.yaw);
        if way.abs() < 2.5 {
            orbit.yaw += way * (dt * 1.7).min(1.0);
        }
        let level = orbit.pitch;
        orbit.pitch += (0.25 - level) * dt * 0.8;
    }
    let ahead = forward(orbit.yaw);
    let right = Vec2::new(-ahead.y, ahead.x);
    let shoulder = tomb.maze.push(hero.at + right * 0.30, 0.24);
    let (up, out) = orbit.pitch.sin_cos();
    let mut free = 0.35;
    while free < 3.1 {
        let next = free + 0.08;
        let p = shoulder - ahead * out * next;
        if tomb.maze.push(p, 0.2).distance(p) > 0.002 || !tomb.maze.sees(shoulder, p) {
            break;
        }
        free = next;
    }
    let far = orbit.far;
    orbit.far = if free < far { far + (free - far) * (dt * 22.0).min(1.0) } else { far + (free - far) * (dt * 3.5).min(1.0) }.min(free + 0.15);
    let far = orbit.far;
    let near = ((1.7 - far) / 1.4).clamp(0.0, 1.0);
    let from = shoulder - ahead * out * far;
    let eye = Vec3::new(from.x, (1.62 + up * far + near * 0.45).clamp(0.35, 2.72), from.y);
    let to = shoulder + ahead * 2.6;
    shot.from = eye;
    shot.to = Vec3::new(to.x, 1.48 - up * 2.6, to.y);
    shot.wide = 62.0;
}

/// Flame and light sit on the bone that the hand holds.
fn torch(
    mut commands: Commands,
    time: Res<Time>,
    heroes: Query<(&Figure, Option<&Explorer>)>,
    mut fires: Query<(Entity, &mut crate::look::Flame, &mut Transform, Has<ChildOf>), (With<TorchFire>, Without<TorchLight>)>,
    mut lights: Query<(&TorchLight, &mut PointLight, &mut Transform)>,
    places: Query<&GlobalTransform>,
    eye: Query<&Transform, (With<crate::look::Eye>, Without<TorchLight>, Without<TorchFire>)>,
    tomb: Option<Res<Tomb>>,
    mood: Res<crate::look::Mood>,
) {
    let Some((figure, hero)) = heroes.iter().find(|h| h.0.model == "explorer") else { return };
    let Some(&bone) = figure.bones.get("torch") else { return };
    let part = hero.map_or(1.0, |h| h.torch);
    let t = time.elapsed_secs();
    let low = if part < 0.2 { 0.75 + 0.25 * (t * 23.0).sin() } else { 1.0 };
    for (e, mut f, mut p, held) in &mut fires {
        f.size = if part > 0.0 { (0.24 + 0.26 * part.sqrt()) * low } else { 0.001 };
        if !held {
            p.translation = CUP;
            commands.entity(e).insert(ChildOf(bone));
        }
    }
    let dusk = if matches!(*mood, crate::look::Mood::Tomb(_)) { 1.0 } else { 0.35 };
    let (Ok(hand), Ok(eye)) = (places.get(bone), eye.single()) else { return };
    // The light burns a little nearer to the camera than the flame, or one would only ever see the dark side of who carries it.
    // And never inside a wall, however close he walks along it.
    let mut fire = hand.transform_point(CUP * 1.6);
    let mut off = eye.translation - fire;
    off.y = 0.0;
    fire += off.normalize_or_zero() * (off.length() * 0.3).min(0.75);
    if let (Some(h), Some(tomb)) = (hero, tomb) {
        let mut at = Vec2::new(fire.x, fire.z);
        if !tomb.maze.sees(h.at, at) {
            at = h.at;
        }
        let at = tomb.maze.push(at, 0.3);
        fire = Vec3::new(at.x, fire.y.max(1.5), at.y);
    }
    let strong = (14_000.0 + 235_000.0 * part.powf(0.6) * low) * flicker(t, 0.2) * dusk;
    for (which, mut l, mut p) in &mut lights {
        l.intensity = strong * if which.fill { 0.11 } else { 1.0 };
        if which.fill {
            p.translation = fire + (eye.translation - fire).clamp_length_max(1.3) + Vec3::Y * 0.3;
            continue;
        }
        p.translation = if p.translation.distance(fire) > 1.5 { fire } else { p.translation.lerp(fire, (time.delta_secs() * 14.0).min(1.0)) };
    }
}

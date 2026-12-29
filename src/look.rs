//! Camera, air and fire. The order of work is that of docs/DESIGN.md: light and shadow, haze, tones, and the camera's own effects last.

use crate::{
    dice::Dice,
    kit::{Kit, Stone, plain},
    save::Options,
    shape::{Shape, noise},
};
use bevy::{
    anti_alias::fxaa::Fxaa,
    core_pipeline::tonemapping::{DebandDither, Tonemapping},
    light::{CascadeShadowConfigBuilder, DirectionalLightShadowMap, GlobalAmbientLight, NotShadowCaster, NotShadowReceiver, PointLightShadowMap},
    post_process::{bloom::Bloom, effect_stack::Vignette},
    prelude::*,
    render::view::{ColorGrading, ColorGradingGlobal, ColorGradingSection},
};
use std::f32::consts::{PI, TAU};

#[derive(Component)]
pub struct Eye;

/// Where the camera stands. Whoever leads the stage writes it.
#[derive(Resource)]
pub struct Shot {
    pub from: Vec3,
    pub to: Vec3,
    /// Degrees from top to bottom.
    pub wide: f32,
    /// Metres of shaking; dies away by itself.
    pub shake: f32,
}
#[derive(Resource, Clone, Copy, PartialEq, Debug)]
pub enum Mood {
    /// Low sun, violet shadows.
    Dusk,
    /// The same place in the morning.
    Dawn,
    /// Under the ground: only fire. The number is the floor.
    Tomb(usize),
}
/// The sun. Everything outside stands in its light.
#[derive(Component)]
struct Sun;
/// Follows the camera, for nobody gets nearer to the sky.
#[derive(Component)]
struct Sky;

/// Fire where this stands. `size` in metres; 0 is out.
#[derive(Component)]
pub struct Flame {
    pub size: f32,
    pub seed: f32,
}
/// Turns to the camera, upright.
#[derive(Component)]
pub struct Upright;
/// Turns to the camera altogether.
#[derive(Component)]
pub struct Facing;

#[derive(Clone, Copy, PartialEq, Debug)]
pub enum Burst {
    Dust,
    Spark,
    Star,
    /// Pieces of a jar.
    Clay,
    Smoke,
}
/// Something flies: what, where, how many, how far.
#[derive(Message, Clone, Copy)]
pub struct Fly(pub Burst, pub Vec3, pub u32, pub f32);

#[derive(Component)]
struct Bit {
    speed: Vec3,
    age: f32,
    life: f32,
    size: f32,
    grows: f32,
    falls: f32,
    spin: Vec3,
    floor: bool,
}

#[derive(SystemSet, Clone, Debug, PartialEq, Eq, Hash)]
pub struct LookSet;
pub struct LookPlugin;
impl Plugin for LookPlugin {
    fn build(&self, app: &mut App) {
        app.insert_resource(Shot { from: Vec3::new(0.0, 2.0, 8.0), to: Vec3::Y, wide: 50.0, shake: 0.0 })
            .insert_resource(Mood::Dusk)
            .insert_resource(ClearColor(Color::BLACK))
            .add_message::<Fly>()
            .add_systems(Startup, eye)
            .add_systems(Update, (dress.run_if(resource_changed::<Mood>.or_else(resource_changed::<Options>)), throw, bits))
            .add_systems(PostUpdate, (look, (flames, facing, sky)).chain().in_set(LookSet).before(TransformSystems::Propagate));
    }
}

fn eye(mut commands: Commands, mut meshes: ResMut<Assets<Mesh>>, mut paints: ResMut<Assets<StandardMaterial>>, screen: Res<crate::Screen>) {
    let mut eye = commands.spawn((
        Eye,
        Camera3d::default(),
        Camera::default(),
        Projection::Perspective(PerspectiveProjection { near: 0.05, far: 900.0, ..default() }),
        Transform::default(),
        // Bevy's other good curves need tables that would have to be carried along.
        Tonemapping::AcesFitted,
        DebandDither::Enabled,
    ));
    if let Some(image) = &screen.image {
        eye.insert(bevy::camera::RenderTarget::Image(image.clone().into()));
    }
    commands.spawn((Sun, DirectionalLight { illuminance: 0.0, shadow_maps_enabled: false, ..default() }, Transform::default()));
    let dome = Mesh::from(Sphere::new(1.0).mesh().uv(40, 28));
    commands.spawn((
        Sky,
        Mesh3d(meshes.add(dome)),
        MeshMaterial3d(paints.add(StandardMaterial { unlit: true, cull_mode: None, fog_enabled: false, ..default() })),
        Transform::from_scale(Vec3::splat(800.0)),
        Visibility::Hidden,
        plain(),
    ));
}

fn mix(a: Vec3, b: Vec3, t: f32) -> Vec3 {
    a.lerp(b, t.clamp(0.0, 1.0))
}
fn rgb(v: Vec3) -> Color {
    Color::linear_rgb(v.x, v.y, v.z)
}
/// Where the sun stands, seen from the ground.
pub fn sun_at(mood: Mood) -> Vec3 {
    match mood {
        Mood::Dusk => Vec3::new(-0.72, 0.30, 0.62).normalize(),
        _ => Vec3::new(0.62, 0.34, 0.70).normalize(),
    }
}

fn dress(
    mut commands: Commands,
    mood: Res<Mood>,
    options: Res<Options>,
    mut images: ResMut<Assets<Image>>,
    mut meshes: ResMut<Assets<Mesh>>,
    eye: Single<Entity, With<Eye>>,
    sun: Single<(&mut DirectionalLight, &mut Transform), With<Sun>>,
    sky: Single<(&Mesh3d, &mut Visibility), With<Sky>>,
    kit: Option<Res<Kit>>,
    mut paints: ResMut<Assets<StandardMaterial>>,
) {
    // Dust takes no light of its own: it is told how bright the place is.
    if let Some(mut dust) = kit.as_ref().and_then(|k| paints.get_mut(&k.smoke)) {
        dust.base_color = match *mood {
            Mood::Dusk => Color::linear_rgba(1.5, 0.86, 0.46, 0.55),
            Mood::Dawn => Color::linear_rgba(1.5, 1.0, 0.62, 0.55),
            Mood::Tomb(_) => Color::linear_rgba(0.42, 0.25, 0.14, 0.6),
        };
    }
    // Every floor is cut from its own stone: golden sandstone, green limestone, red granite.
    if let Some(kit) = &kit {
        let floor = if let Mood::Tomb(floor) = *mood { floor.min(2) } else { 0 };
        for (kind, tint) in [(Stone::Wall, 1.0), (Stone::Floor, 1.0), (Stone::Glyphs, 0.5)] {
            let to = [Vec3::ONE, Vec3::new(0.52, 0.86, 0.80), Vec3::new(0.92, 0.48, 0.42)][floor];
            if let Some(mut paint) = kit.stone.get(&kind).and_then(|h| paints.get_mut(h)) {
                paint.base_color = rgb(Vec3::ONE.lerp(to, tint));
            }
        }
    }
    let q = usize::from(options.quality);
    let (mut light, mut at) = sun.into_inner();
    let (dome, mut seen) = sky.into_inner();
    let outside = !matches!(*mood, Mood::Tomb(_));
    commands.insert_resource(DirectionalLightShadowMap { size: [1024, 2048, 4096][q] });
    commands.insert_resource(PointLightShadowMap { size: [512, 1024, 2048][q] });
    *seen = if outside { Visibility::Inherited } else { Visibility::Hidden };
    let from = sun_at(*mood);
    *at = Transform::from_translation(from).looking_at(Vec3::ZERO, Vec3::Y);
    light.illuminance = match *mood {
        Mood::Dusk => 9200.0,
        Mood::Dawn => 6800.0,
        Mood::Tomb(_) => 0.0,
    };
    light.shadow_maps_enabled = outside;
    let (top, low, ground, haze);
    match *mood {
        Mood::Dusk => {
            light.color = Color::linear_rgb(1.0, 0.62, 0.30);
            (top, low, ground) = (Vec3::new(0.10, 0.10, 0.34), Vec3::new(1.0, 0.47, 0.22), Vec3::new(0.42, 0.22, 0.20));
            haze = (Vec3::new(0.86, 0.42, 0.26), 60.0, 420.0);
        }
        Mood::Dawn => {
            light.color = Color::linear_rgb(1.0, 0.72, 0.42);
            (top, low, ground) = (Vec3::new(0.12, 0.26, 0.58), Vec3::new(1.0, 0.66, 0.40), Vec3::new(0.46, 0.30, 0.24));
            haze = (Vec3::new(0.95, 0.62, 0.42), 60.0, 460.0);
        }
        // Each floor has its own air: dusty violet, cold teal, deep red.
        Mood::Tomb(floor) => {
            let tint = [Vec3::new(0.30, 0.20, 0.42), Vec3::new(0.12, 0.30, 0.38), Vec3::new(0.40, 0.15, 0.22)][floor.min(2)];
            (top, low, ground) = (tint * 0.8, tint, mix(tint, Vec3::new(0.5, 0.25, 0.1), 0.5));
            haze = (tint * 0.045, 5.0, 26.0);
        }
    }
    let strength = if outside { 620.0 } else { 105.0 };
    commands.insert_resource(ClearColor(rgb(haze.0)));
    commands.insert_resource(GlobalAmbientLight { color: rgb(low), brightness: strength * 0.12, ..default() });
    let env = EnvironmentMapLight { intensity: strength, ..EnvironmentMapLight::hemispherical_gradient(&mut images, rgb(top * 1.2), rgb(low), rgb(ground)) };
    commands.entity(*eye).insert((
        env,
        Bloom { intensity: if outside { 0.10 } else { 0.16 }, max_mip_dimension: if q == 0 { 256 } else { 512 }, ..Bloom::NATURAL },
        ColorGrading {
            global: ColorGradingGlobal { exposure: [0.35, 0.05, 0.55][if !outside { 2 } else { usize::from(*mood == Mood::Dawn) }], post_saturation: 1.12, ..default() },
            shadows: ColorGradingSection { lift: 0.0, ..default() },
            midtones: ColorGradingSection { contrast: 1.04, ..default() },
            highlights: ColorGradingSection::default(),
        },
        Vignette { intensity: if q == 0 { 0.0 } else { 0.45 }, radius: 1.1, smoothness: 1.2, color: Color::linear_rgb(0.02, 0.01, 0.03), ..default() },
        DistanceFog {
            color: rgb(haze.0),
            directional_light_color: if outside { Color::linear_rgba(1.0, 0.6, 0.3, 0.45) } else { Color::NONE },
            directional_light_exponent: 9.0,
            falloff: FogFalloff::Linear { start: haze.1, end: haze.2 },
        },
        if q == 2 { Msaa::Sample4 } else { Msaa::Off },
        Fxaa { enabled: q == 1, ..default() },
    ));
    let mut cascades = CascadeShadowConfigBuilder { num_cascades: if q == 2 { 3 } else { 1 }, maximum_distance: [35.0, 45.0, 90.0][q], ..default() };
    if q == 2 {
        cascades.first_cascade_far_bound = 14.0;
    }
    commands.queue(move |world: &mut World| {
        let mut suns = world.query_filtered::<Entity, With<Sun>>();
        if let Ok(e) = suns.single(world) {
            world.entity_mut(e).insert(cascades.build());
        }
    });
    // The sky is painted on the corners of a ball: bands of colour, and brighter round the sun.
    if outside && let Some(mut mesh) = meshes.get_mut(&dome.0) {
        let places: Vec<Vec3> = mesh.attribute(Mesh::ATTRIBUTE_POSITION).and_then(|a| a.as_float3()).unwrap_or_default().iter().map(|&p| p.into()).collect();
        let bands = if *mood == Mood::Dusk {
            [Vec3::new(1.0, 0.50, 0.20), Vec3::new(0.95, 0.36, 0.28), Vec3::new(0.42, 0.20, 0.42), Vec3::new(0.07, 0.08, 0.26)]
        } else {
            [Vec3::new(1.0, 0.70, 0.40), Vec3::new(0.98, 0.58, 0.42), Vec3::new(0.42, 0.46, 0.66), Vec3::new(0.08, 0.20, 0.50)]
        };
        let ink: Vec<[f32; 4]> = places
            .into_iter()
            .map(|p| {
                let h = p.y.max(0.0).powf(0.75) * 3.0;
                let i = (h as usize).min(2);
                let near = p.dot(from).max(0.0);
                let c = mix(bands[i], bands[i + 1], h - i as f32) + Vec3::new(1.0, 0.62, 0.28) * (near.powi(8) * 0.35 + near.powi(90) * 1.4);
                [c.x, c.y, c.z, 1.0]
            })
            .collect();
        mesh.insert_attribute(Mesh::ATTRIBUTE_COLOR, ink);
    }
}

fn look(mut shot: ResMut<Shot>, time: Res<Time>, eye: Single<(&mut Transform, &mut Projection), With<Eye>>) {
    let (mut at, mut lens) = eye.into_inner();
    let t = time.elapsed_secs();
    let jolt = Vec3::new((t * 47.0).sin() + (t * 31.0).cos(), (t * 53.0).sin(), (t * 41.0).cos()) * shot.shake * 0.6;
    *at = Transform::from_translation(shot.from + jolt).looking_at(shot.to + jolt * 0.4, Vec3::Y);
    shot.shake *= (-2.2 * time.delta_secs()).exp();
    if shot.shake < 0.001 {
        shot.shake = 0.0;
    }
    if let Projection::Perspective(p) = &mut *lens
        && (p.fov - shot.wide.to_radians()).abs() > 1e-4
    {
        p.fov = shot.wide.to_radians();
    }
}
fn sky(eye: Single<&Transform, (With<Eye>, Without<Sky>)>, sky: Single<&mut Transform, With<Sky>>) {
    sky.into_inner().translation = eye.translation;
}

// ---- fire and what flies ------------------------------------------------------------------------------------------------

/// Puts a flame and its glow there.
pub fn fire(kit: &Kit, at: Vec3, size: f32, seed: f32) -> impl Bundle {
    (
        Flame { size, seed },
        Mesh3d(kit.flames[0].clone()),
        MeshMaterial3d(kit.flame.clone()),
        Transform::from_translation(at).with_scale(Vec3::splat(size.max(0.001))),
        plain(),
        children![(Mesh3d(kit.card.clone()), MeshMaterial3d(kit.glow.clone()), Transform::from_xyz(0.0, 0.35, -0.02).with_scale(Vec3::splat(2.3)), plain())],
    )
}
fn flames(
    time: Res<Time>,
    kit: Option<Res<Kit>>,
    eye: Single<&GlobalTransform, With<Eye>>,
    parents: Query<&GlobalTransform, Without<Flame>>,
    mut all: Query<(&Flame, &mut Transform, &mut Mesh3d, Option<&ChildOf>)>,
) {
    let Some(kit) = kit else { return };
    let t = time.elapsed_secs();
    for (flame, mut at, mut mesh, up) in &mut all {
        let turn = up.and_then(|u| parents.get(u.parent()).ok()).map_or(Quat::IDENTITY, |g| g.rotation());
        let here = up.and_then(|u| parents.get(u.parent()).ok()).map_or(at.translation, |g| g.transform_point(at.translation));
        let to = eye.translation() - here;
        at.rotation = turn.inverse() * Quat::from_rotation_y(to.x.atan2(to.z));
        let beat = 1.0 + 0.09 * (t * 9.0 + flame.seed * 5.0).sin() + 0.06 * (t * 17.0 + flame.seed).sin();
        at.scale = Vec3::new(1.0 + (beat - 1.0) * 0.5, beat, 1.0) * flame.size.max(0.001);
        let frame = &kit.flames[((t * 15.0 + flame.seed * 16.0) as usize) % 16];
        if mesh.0 != *frame {
            mesh.0 = frame.clone();
        }
    }
}
fn facing(eye: Single<&Transform, With<Eye>>, mut up: Query<&mut Transform, (With<Upright>, Without<Eye>)>, mut all: Query<&mut Transform, (With<Facing>, Without<Eye>, Without<Upright>)>) {
    for mut at in &mut up {
        let to = eye.translation - at.translation;
        at.rotation = Quat::from_rotation_y(to.x.atan2(to.z));
    }
    for mut at in &mut all {
        at.rotation = eye.rotation;
    }
}
/// How bright a fire is just now, around 1.
pub fn flicker(t: f32, seed: f32) -> f32 {
    0.94 + 0.06 * noise(Vec3::new(t * 7.0, seed * 13.0, 0.0)) + 0.05 * (t * 11.3 + seed * 7.0).sin()
}

fn throw(mut commands: Commands, mut asked: MessageReader<Fly>, kit: Option<Res<Kit>>, options: Res<Options>, flying: Query<(), With<Bit>>, mut dice: Local<Option<Dice>>) {
    let Some(kit) = kit else { return };
    let dice = dice.get_or_insert_with(|| Dice::new(77));
    let most = [90, 160, 320][usize::from(options.quality)];
    let mut there = flying.iter().count();
    for &Fly(kind, at, count, far) in asked.read() {
        for _ in 0..count {
            if there >= most {
                break;
            }
            there += 1;
            let a = dice.between(0.0, TAU);
            let out = Vec3::new(a.cos(), 0.0, a.sin()) * dice.between(0.2, 1.0);
            let start = at + out * far * 0.12;
            let mut bit = Bit { speed: Vec3::ZERO, age: 0.0, life: 1.0, size: 0.1, grows: 0.0, falls: 0.0, spin: Vec3::ZERO, floor: false };
            let place = Transform::from_translation(start).with_scale(Vec3::splat(0.001));
            match kind {
                Burst::Dust | Burst::Smoke => {
                    let up = if kind == Burst::Smoke { 0.7 } else { 0.35 };
                    bit = Bit { speed: out * far + Vec3::Y * up * dice.between(0.3, 1.0), life: dice.between(0.8, 1.7), size: dice.between(0.2, 0.5) * far.max(0.6), grows: 1.4, ..bit };
                    commands.spawn((bit, Facing, Mesh3d(kit.card.clone()), MeshMaterial3d(kit.smoke.clone()), place, plain()));
                }
                Burst::Spark => {
                    bit = Bit { speed: out * far + Vec3::Y * dice.between(0.6, 2.4), life: dice.between(0.35, 1.0), size: dice.between(0.03, 0.07), falls: 1.5, ..bit };
                    commands.spawn((bit, Facing, Mesh3d(kit.card.clone()), MeshMaterial3d(kit.star.clone()), place, plain()));
                }
                Burst::Star => {
                    bit = Bit { speed: out * far + Vec3::Y * dice.between(0.3, 1.6), life: dice.between(0.4, 0.9), size: dice.between(0.10, 0.26), falls: 1.0, ..bit };
                    commands.spawn((bit, Facing, Mesh3d(kit.card.clone()), MeshMaterial3d(kit.star.clone()), place, plain()));
                }
                Burst::Clay => {
                    let which = ["shard_a", "shard_b", "shard_c"][dice.below(3)];
                    let spin = Vec3::new(dice.between(-9.0, 9.0), dice.between(-9.0, 9.0), dice.between(-9.0, 9.0));
                    bit = Bit { speed: out * far + Vec3::Y * dice.between(1.0, 3.2), life: dice.between(2.0, 3.0), size: dice.between(0.6, 1.3), falls: 9.8, spin, floor: true, ..bit };
                    commands.spawn((bit, crate::kit::prop(&kit, which, place)));
                }
            }
        }
    }
}
fn bits(mut commands: Commands, time: Res<Time>, mut all: Query<(Entity, &mut Bit, &mut Transform)>) {
    let dt = time.delta_secs();
    for (e, mut b, mut at) in &mut all {
        b.age += dt;
        if b.age >= b.life {
            commands.entity(e).try_despawn();
            continue;
        }
        b.speed.y -= b.falls * dt;
        if !b.floor {
            b.speed *= (-1.6 * dt).exp();
        }
        at.translation += b.speed * dt;
        if b.floor {
            let spin = b.spin * dt;
            at.rotation = Quat::from_scaled_axis(spin) * at.rotation;
            if at.translation.y < 0.04 {
                at.translation.y = 0.04;
                b.speed = Vec3::new(b.speed.x * 0.5, -b.speed.y * 0.25, b.speed.z * 0.5);
                b.spin *= 0.4;
            }
        }
        let t = b.age / b.life;
        let whole = if b.floor { ((1.0 - t) * 6.0).min(1.0) } else { (t * 8.0).min(1.0) * (1.0 - t).powf(0.6) };
        at.scale = Vec3::splat((b.size * (1.0 + b.grows * t) * whole).max(0.001));
    }
}

// ---- outside ------------------------------------------------------------------------------------------------------------

/// The height of the sand. Level before the portal, which looks to +z from the origin.
pub fn dune(x: f32, z: f32) -> f32 {
    let far = Vec2::new(x * 0.8, z - 6.0).length();
    let hills = noise(Vec3::new(x * 0.028, 0.3, z * 0.034)) * 9.0 + noise(Vec3::new(x * 0.09, 5.3, z * 0.12)) * 1.5 - 3.2;
    let rough = ((far - 16.0) / 45.0).clamp(0.0, 1.0);
    hills * rough * rough * (3.0 - 2.0 * rough) + noise(Vec3::new(x * 0.35, 9.0, z * 0.5)) * 0.12
}
#[derive(Component)]
pub struct Outside;

/// The place before the pyramid. The portal stands at the origin with its steps to +z. `tag` goes on everything.
pub fn outside<T: Bundle + Clone>(commands: &mut Commands, kit: &Kit, meshes: &mut Assets<Mesh>, mood: Mood, tag: T) {
    let mut sand = Shape::default();
    let ink = |p: Vec3, n: Vec3| {
        let c = 0.72 + 0.34 * noise(p * 0.08) - (1.0 - n.y) * 0.6;
        [c, c * 0.96, c * 0.94, 1.0]
    };
    sand.land(Vec2::new(-60.0, -50.0), Vec2::new(60.0, 70.0), (150, 150), 0.25, &dune, &ink);
    commands.spawn((tag.clone(), Outside, Mesh3d(meshes.add(sand.mesh())), MeshMaterial3d(kit.stone[&Stone::Sand].clone()), Transform::default()));
    // Farther out coarser, a little lower where the two lie on each other.
    let mut far = Shape::default();
    let low = |x: f32, z: f32| dune(x, z) - if x.abs() < 58.0 && z > -48.0 && z < 68.0 { 4.0 } else { 0.0 };
    far.land(Vec2::new(-420.0, -420.0), Vec2::new(420.0, 420.0), (140, 140), 0.25, &low, &ink);
    commands.spawn((tag.clone(), Outside, Mesh3d(meshes.add(far.mesh())), MeshMaterial3d(kit.stone[&Stone::Sand].clone()), Transform::default(), NotShadowCaster));
    let mut put = |name: &str, x: f32, z: f32, yaw: f32, size: f32| {
        let at = Transform::from_xyz(x, dune(x, z) - 0.05, z).with_rotation(Quat::from_rotation_y(yaw)).with_scale(Vec3::splat(size));
        commands.spawn((tag.clone(), Outside, crate::kit::prop(kit, name, at)));
    };
    put("pyramid", 0.0, -33.0, 0.0, 1.0);
    put("pyramid", -150.0, -130.0, 0.3, 0.9);
    put("pyramid", 175.0, -190.0, 0.9, 1.3);
    put("portal", 0.0, 0.0, 0.0, 1.0);
    for side in [-1.0, 1.0] {
        put("colossus", side * 11.0, 4.5, 0.0, 1.0);
        put("sphinx", side * 7.0, 17.0, -side * PI / 2.0 * 0.92, 0.8);
    }
    let mut dice = Dice::new(11);
    for (x, z, s) in [(-16.0, 14.0, 1.1), (-19.0, 11.0, 0.9), (17.0, 15.0, 1.0), (21.0, 20.0, 1.25), (-24.0, 27.0, 1.2), (14.5, 31.0, 0.9)] {
        put(if s < 1.0 { "palm_small" } else { "palm" }, x, z, dice.between(0.0, TAU), s);
    }
    for i in 0..26 {
        let (x, z) = (dice.between(13.0, 48.0) * if i % 2 == 0 { 1.0 } else { -1.0 }, dice.between(3.0, 58.0));
        put(["rock_a", "rock_b", "rock_c"][i % 3], x, z, dice.between(0.0, TAU), dice.between(0.5, 1.5));
    }
    for i in 0..40 {
        let (x, z) = (dice.between(6.0, 30.0) * if i % 2 == 0 { 1.0 } else { -1.0 }, dice.between(8.0, 42.0));
        put("grass", x, z, dice.between(0.0, TAU), dice.between(0.6, 1.3));
    }
    put("tent", 13.0, 24.0, -2.2, 1.0);
    put("camel", 9.0, 25.0, -2.0, 1.0);
    // Fire burns deep in the hall behind the portal.
    for (y, size) in [(3.6, 3.4), (4.4, 7.0)] {
        commands.spawn((tag.clone(), Outside, Mesh3d(kit.card.clone()), MeshMaterial3d(kit.glow.clone()), Transform::from_xyz(0.0, y, -9.2).with_scale(Vec3::splat(size)), plain()));
    }
    let sun = sun_at(mood);
    for i in 0..16 {
        let a = i as f32 / 16.0 * TAU + dice.between(-0.1, 0.1);
        let up = dice.between(0.12, 0.42);
        let to = Vec3::new(a.cos(), up, a.sin()).normalize() * 640.0;
        let wide = dice.between(170.0, 330.0);
        let turn = Quat::from_rotation_y((-to.x).atan2(-to.z));
        commands.spawn((
            tag.clone(),
            Outside,
            Mesh3d(kit.card.clone()),
            MeshMaterial3d(kit.clouds[i % 3].clone()),
            Transform::from_translation(to).with_rotation(turn).with_scale(Vec3::new(wide, wide * 0.42, 1.0)),
            NotShadowCaster,
            NotShadowReceiver,
        ));
    }
    commands.spawn((tag, Outside, Facing, Mesh3d(kit.card.clone()), MeshMaterial3d(kit.sun.clone()), Transform::from_translation(sun * 700.0).with_scale(Vec3::splat(150.0)), plain()));
}

//! One floor of the pyramid as the player sees it: stone, fire, treasure, traps, and walls that move.

use crate::{
    Here, Say, Stage,
    beasts::{self, Kind},
    dice::Dice,
    hero::Explorer,
    kit::{Figure, Kit, Stone, figure, plain, prop},
    look::{Burst, Fly, Mood, Shot, fire, flicker},
    maze::{CELL, Cell, Edge, HIGH, Hall, Maze, POST, SEALS, Thing, WALL, cell, out_of},
    puzzle::Wish,
    save::Options,
    shape::{Shape, noise},
    sound::Hear,
};
use bevy::{light::NotShadowCaster, prelude::*};
use std::{
    collections::HashMap,
    f32::consts::{FRAC_PI_2, PI},
};

/// What the player has on this way through the pyramid.
#[derive(Resource, Clone, Debug)]
pub struct Run {
    pub seed: u64,
    pub floor: usize,
    pub hearts: i32,
    pub gold: u32,
    pub time: f32,
    pub falls: u32,
}
pub const HEARTS: i32 = 3;
pub const MOST_HEARTS: i32 = 5;
impl Default for Run {
    fn default() -> Self {
        Self { seed: 1, floor: 0, hearts: HEARTS, gold: 0, time: 0.0, falls: 0 }
    }
}

#[derive(Resource)]
pub struct Tomb {
    pub maze: Maze,
    pub dice: Dice,
    pub seals: usize,
    pub gold: usize,
    /// Cells the player has seen, by rows.
    pub seen: Vec<bool>,
    /// The last fire: here one wakes up again.
    pub back: Vec2,
    pub wish: Wish,
    pub open: bool,
    pub king: bool,
    /// Counts up when the map has to be drawn anew.
    pub changed: u32,
    /// Round things to walk around, with how wide they are.
    solids: Vec<(Vec2, f32)>,
    walls: HashMap<Edge, Entity>,
    fit: Fit,
}
impl Tomb {
    /// Where somebody may stand who wants to be there.
    pub fn push(&self, at: Vec2, wide: f32) -> Vec2 {
        let mut at = out_of(at, wide, self.altar(), Vec2::new(0.8, 0.62));
        for &(p, w) in &self.solids {
            let away = at - p;
            if away.length_squared() < (w + wide).powi(2) {
                at = p + away.normalize_or(Vec2::X) * (w + wide);
            }
        }
        self.maze.push(at, wide)
    }
    pub fn altar(&self) -> Vec2 {
        self.maze.sanctum.middle()
    }
    pub fn index(&self, c: Cell) -> usize {
        (c.z * self.maze.w + c.x) as usize
    }
}
/// Meshes that a new wall needs as well.
struct Fit {
    walls: Vec<(Handle<Mesh>, Stone)>,
    shade: Handle<Mesh>,
    drifts: Vec<Handle<Mesh>>,
    dark: Handle<StandardMaterial>,
}

#[derive(Component)]
pub struct Brazier {
    pub lit: bool,
    pub at: Vec2,
    flame: Entity,
}
#[derive(Component)]
pub struct Jar;
#[derive(Component, Clone, Copy, PartialEq, Debug)]
pub enum Item {
    Seal,
    Gold,
    Heart,
}
/// Turns round and hangs in the air.
#[derive(Component)]
pub struct Floating(pub f32);
#[derive(Component)]
pub struct Spikes {
    pub at: Vec2,
    pub since: f32,
    pub up: f32,
}
#[derive(Component)]
struct Slab {
    /// Seconds until it moves, and how far it is.
    wait: f32,
    part: f32,
    rises: bool,
}
#[derive(Component)]
struct Door;
/// One of the lights that go where braziers burn near the player.
#[derive(Component)]
struct FireLight {
    whose: Option<Entity>,
    part: f32,
}
#[derive(Component)]
struct Bat {
    flies: f32,
    to: Vec3,
}

pub struct TombPlugin;
impl Plugin for TombPlugin {
    fn build(&self, app: &mut App) {
        app.init_resource::<Run>().add_systems(OnEnter(Stage::Maze), build).add_systems(
            Update,
            (slabs, braziers, items, spikes, bats, door, sight).run_if(in_state(Stage::Maze)).run_if(crate::running),
        );
        app.add_systems(Update, (fire_lights, float));
    }
}

// ---- the building ---------------------------------------------------------------------------------------------------------

fn smooth(x: f32) -> f32 {
    let x = x.clamp(0.0, 1.0);
    x * x * (3.0 - 2.0 * x)
}
/// Stone is never of one shade; near the floor it is dirtier.
pub fn grime(p: Vec3, dark: f32) -> [f32; 4] {
    let n = 0.72 + 0.26 * noise(p * 0.55) + 0.22 * noise(p * 2.3 + 7.0);
    let c = n * dark;
    [c, c * (0.95 + 0.05 * dark), c * (0.90 + 0.10 * dark), 1.0]
}
const TOP: f32 = 2.94;
const EACH: f32 = 1.0 / 3.2;

fn fit(meshes: &mut Assets<Mesh>, paints: &mut Assets<StandardMaterial>) -> Fit {
    let half = CELL / 2.0 - WALL / 2.0;
    let mut walls = Vec::new();
    for i in 0..7 {
        let mut s = Shape::default();
        let glyphs = i >= 4;
        let far = i as f32 * 17.3;
        let ink = move |p: Vec3, _: Vec3| {
            let corner = smooth((half - p.x.abs()) / 0.55);
            let ao = (0.42 + 0.58 * smooth(p.y / 0.7)) * (0.55 + 0.45 * smooth((TOP - p.y) / 0.5)) * (0.55 + 0.45 * corner);
            grime(p + Vec3::new(far, 0.0, far), ao)
        };
        for side in [1.0, -1.0] {
            let from = Vec3::new(-half * side, 0.0, WALL / 2.0 * side);
            let shift = if glyphs { (i - 4) as f32 * 0.25 } else { i as f32 * 0.37 + side * 0.11 };
            s.face(from, Vec3::X * half * 2.0 * side, Vec3::Y * TOP, (10, 9), (Vec2::new(shift, if glyphs { 0.98 } else { 1.0 }), Vec2::splat(EACH)), &ink);
        }
        s.face(Vec3::new(-half, TOP, WALL / 2.0), Vec3::X * half * 2.0, Vec3::NEG_Z * WALL, (4, 1), (Vec2::ZERO, Vec2::splat(EACH)), &|p, _| grime(p, 0.8));
        walls.push((meshes.add(s.mesh()), if glyphs { Stone::Glyphs } else { Stone::Wall }));
    }
    // The dark in the corner where stone meets stone.
    let mut s = Shape::default();
    for (y, up, most) in [(0.014, 1.0, 0.72), (HIGH - 0.014, -1.0, 0.8)] {
        for side in [1.0, -1.0] {
            let ink = move |p: Vec3, _: Vec3| {
                let t = 1.0 - ((p.z.abs() - WALL / 2.0) / 0.75).clamp(0.0, 1.0);
                let ends = smooth((CELL / 2.0 - p.x.abs()) / 0.2);
                [0.02, 0.01, 0.02, most * t * t * ends]
            };
            let from = Vec3::new(-CELL / 2.0 * side * up, y, (WALL / 2.0 + 0.75) * side);
            let from = if up > 0.0 { from } else { Vec3::new(from.x, y, (WALL / 2.0 + 0.75) * side) };
            s.face(from, Vec3::X * CELL * side * up, Vec3::NEG_Z * 0.75 * side, (8, 4), (Vec2::ZERO, Vec2::ONE), &ink);
        }
    }
    let shade = meshes.add(s.mesh());
    // Sand blown against the foot of the wall.
    let drifts = (0..4)
        .map(|i| {
            let mut s = Shape::default();
            let far = i as f32 * 9.1;
            for side in [1.0f32, -1.0] {
                let height = move |x: f32, z: f32| {
                    let t = ((z.abs() - WALL / 2.0) / 0.9).clamp(0.0, 1.0);
                    let much = noise(Vec3::new(x * 0.7 + far, side, 1.0)) * smooth((1.55 - x.abs()) / 0.5);
                    (0.52 * much - 0.12) * (1.0 - t).powi(2) - 0.03 * t - 0.004
                };
                let (a, b) = (side * WALL / 2.0, side * (WALL / 2.0 + 0.9));
                s.land(Vec2::new(-1.6, a.min(b)), Vec2::new(1.6, a.max(b)), (20, 9), 0.25, &height, &|p, _| grime(p + far, 0.86));
            }
            meshes.add(s.mesh())
        })
        .collect();
    let dark = paints.add(StandardMaterial { unlit: true, alpha_mode: AlphaMode::Blend, fog_enabled: false, depth_bias: 40.0, ..default() });
    Fit { walls, shade, drifts, dark }
}
fn place(e: Edge) -> Transform {
    let m = e.middle();
    Transform::from_xyz(m.x, 0.0, m.y).with_rotation(Quat::from_rotation_y(if e.across { 0.0 } else { FRAC_PI_2 }))
}
fn wall(commands: &mut Commands, kit: &Kit, fit: &Fit, dice: &mut Dice, e: Edge) -> Entity {
    let glyphs = dice.chance(0.3);
    let i = if glyphs { 4 + dice.below(3) } else { dice.below(4) };
    let (mesh, stone) = &fit.walls[i];
    let drift = dice.chance(0.7).then(|| fit.drifts[dice.below(4)].clone());
    let turned = place(e).with_rotation(place(e).rotation * Quat::from_rotation_y(if dice.chance(0.5) { PI } else { 0.0 }));
    commands
        .spawn((Here, Mesh3d(mesh.clone()), MeshMaterial3d(kit.stone[stone].clone()), turned, Visibility::default()))
        .with_children(|c| {
            c.spawn((Mesh3d(fit.shade.clone()), MeshMaterial3d(fit.dark.clone()), plain()));
            if let Some(d) = drift {
                c.spawn((Mesh3d(d), MeshMaterial3d(kit.stone[&Stone::Sand].clone()), NotShadowCaster));
            }
        })
        .id()
}

/// Everything that never moves, in pieces of 4 by 4 cells, so that what is out of sight is not drawn.
fn stone(maze: &Maze, kit: &Kit, commands: &mut Commands, meshes: &mut Assets<Mesh>) {
    let mut parts: HashMap<(i32, i32, Stone), Shape> = HashMap::new();
    let mut part = |x: i32, z: i32, s: Stone, make: &dyn Fn(&mut Shape)| make(parts.entry((x / 4, z / 4, s)).or_default());
    let beyond = cell(maze.door.x, -1);
    for c in maze.cells().chain([beyond]) {
        let (x, z) = (c.x as f32 * CELL, c.z as f32 * CELL);
        part(c.x, c.z.max(0), Stone::Floor, &|s| {
            // The way people went is worn and paler.
            let ink = |p: Vec3, _: Vec3| {
                let to = (Vec2::new(p.x, p.z) - c.middle()).length();
                grime(p, 1.12 - 0.22 * smooth(to / 2.2))
            };
            s.face(Vec3::new(x, 0.0, z + CELL), Vec3::X * CELL, Vec3::NEG_Z * CELL, (6, 6), (Vec2::new(x, z + CELL) * EACH, Vec2::splat(EACH)), &ink);
        });
        part(c.x, c.z.max(0), Stone::Ceiling, &|s| {
            s.face(Vec3::new(x, HIGH, z), Vec3::X * CELL, Vec3::Z * CELL, (4, 4), (Vec2::new(x, z) * EACH, Vec2::splat(EACH)), &|p, _| grime(p, 0.8));
        });
    }
    let within = |h: &Hall, e: Edge| e.cells().iter().all(|&c| h.has(c));
    let halls = || std::iter::once(&maze.sanctum).chain(&maze.halls);
    for e in maze.edges().filter(|&e| !halls().any(|h| within(h, e))) {
        let m = e.middle();
        let (along, out) = if e.across { (Vec3::X, Vec3::Z) } else { (Vec3::NEG_Z, Vec3::X) };
        let m = Vec3::new(m.x, 0.0, m.y);
        part(e.x.min(maze.w - 1), e.z.min(maze.h - 1), Stone::Trim, &|s| {
            let (l, deep, high) = (CELL / 2.0 - 0.1, 0.27, HIGH - TOP + 0.04);
            let ink = |p: Vec3, n: Vec3| grime(p, if n.y < -0.5 { 0.55 } else { 0.6 + 0.4 * smooth((HIGH - p.y) / 0.4) });
            for side in [1.0, -1.0] {
                let from = m + Vec3::Y * (HIGH - high) + out * deep * side - along * l * side;
                s.face(from, along * side * 2.0 * l, Vec3::Y * high, (6, 2), (Vec2::new(m.x * EACH + m.z * EACH, 1.0), Vec2::new(EACH, 1.0 / high)), &ink);
            }
            let from = m + Vec3::Y * (HIGH - high) + out * -deep - along * l;
            s.face(from, along * 2.0 * l, out * deep * 2.0, (4, 1), (Vec2::new(0.0, 0.3), Vec2::new(EACH, 0.4)), &ink);
        });
    }
    let bare = |x: i32, z: i32| halls().any(|h| x > h.x && z > h.z && x < h.x + h.w && z < h.z + h.h);
    for x in 0..=maze.w {
        for z in 0..=maze.h {
            if bare(x, z) {
                continue;
            }
            let m = Vec3::new(x as f32 * CELL, 0.0, z as f32 * CELL);
            part(x.min(maze.w - 1), z.min(maze.h - 1), Stone::Limestone, &|s| {
                let ink = |p: Vec3, _: Vec3| {
                    let ao = (0.45 + 0.55 * smooth(p.y / 0.6)) * (0.55 + 0.45 * smooth((HIGH - p.y) / 0.6));
                    grime(p, ao)
                };
                let mut block = |w: f32, low: f32, high: f32, cut: f32| s.block(m + Vec3::new(-w, low, -w), m + Vec3::new(w, high, w), cut, 0.42, &ink);
                block(POST, 0.0, HIGH, 0.05);
                block(POST + 0.09, -0.1, 0.30, 0.05);
                block(POST + 0.05, 0.28, 0.40, 0.04);
                block(POST + 0.05, 2.62, 2.74, 0.04);
                block(POST + 0.10, 2.72, 3.0, 0.05);
            });
        }
    }
    for ((_, _, kind), shape) in parts {
        commands.spawn((Here, Mesh3d(meshes.add(shape.mesh())), MeshMaterial3d(kit.stone[&kind].clone()), Transform::default()));
    }
}

fn flat(at: Vec2, y: f32) -> Vec3 {
    Vec3::new(at.x, y, at.y)
}

pub fn build(
    mut commands: Commands,
    kit: Res<Kit>,
    mut run: ResMut<Run>,
    mut meshes: ResMut<Assets<Mesh>>,
    mut paints: ResMut<Assets<StandardMaterial>>,
    mut mood: ResMut<Mood>,
    mut say: ResMut<Say>,
    options: Res<Options>,
) {
    let floor = run.floor;
    *mood = Mood::Tomb(floor);
    let seed = run.seed.wrapping_mul(31).wrapping_add(floor as u64);
    let maze = Maze::new(floor, seed);
    let mut dice = Dice::new(seed ^ 0xF00D);
    run.hearts = run.hearts.max(HEARTS);
    let fit = fit(&mut meshes, &mut paints);
    stone(&maze, &kit, &mut commands, &mut meshes);
    let mut walls = HashMap::new();
    for e in maze.edges().filter(|&e| !maze.open(e) && e != maze.door) {
        walls.insert(e, wall(&mut commands, &kit, &fit, &mut dice, e));
    }
    // The small room behind the door, with daylight at its end.
    let beyond = cell(maze.door.x, -1);
    for side in [1, 3, 0] {
        wall(&mut commands, &kit, &fit, &mut dice, beyond.edge(side));
    }
    let mut lit_card = |light: Vec3, alpha: AlphaMode| paints.add(StandardMaterial { base_color: Color::linear_rgb(light.x, light.y, light.z), unlit: true, alpha_mode: alpha, cull_mode: None, ..default() });
    let day = lit_card(Vec3::new(5.0, 3.6, 2.2), AlphaMode::Opaque);
    let deep = lit_card(Vec3::new(0.060, 0.018, 0.006), AlphaMode::Opaque);
    let beam_paint = lit_card(Vec3::new(1.0, 0.78, 0.5), AlphaMode::Add);
    let door = place(maze.door);
    commands.spawn((Here, Door, prop(&kit, "seal_door", door)));
    let d = maze.door.middle();
    commands.spawn((Here, Mesh3d(kit.card.clone()), MeshMaterial3d(deep), Transform::from_xyz(d.x, 1.3, d.y - CELL + 0.25).with_scale(Vec3::new(1.8, 2.6, 1.0)), plain()));
    // Brightest low in the middle, where the stairs lead on.
    for (y, size, near) in [(0.7, Vec3::new(3.0, 2.8, 1.0), 0.32), (0.3, Vec3::new(1.7, 1.5, 1.0), 0.36)] {
        commands.spawn((Here, Mesh3d(kit.card.clone()), MeshMaterial3d(kit.glow.clone()), Transform::from_xyz(d.x, y, d.y - CELL + near).with_scale(size), plain()));
    }
    let s = maze.start.edge(2);
    commands.spawn((Here, prop(&kit, "seal_door", place(s).with_translation(flat(s.middle(), 0.0) - Vec3::Z * 0.16).with_rotation(Quat::from_rotation_y(PI)))));

    // Daylight in the halls: something to find one's way by.
    let beam = {
        let mut s = Shape::default();
        for i in 0..4 {
            let turn = Quat::from_rotation_y(i as f32 * FRAC_PI_2);
            for wide in [1.0, 0.72] {
                let (a, b) = (turn * Vec3::new(-0.95 * wide, 0.0, 0.95 * wide), turn * Vec3::new(0.95 * wide, 0.0, 0.95 * wide));
                let up = turn * Vec3::new(0.0, HIGH, -0.42 * wide);
                s.face(a, b - a, up, (6, 8), (Vec2::ZERO, Vec2::ONE), &|p, _| {
                    let side = (turn.inverse() * p).x / (0.95 * wide);
                    let l = 0.05 * smooth(p.y / 2.0 + 0.1) * (1.0 - side * side).max(0.0);
                    [l, l, l, 1.0]
                });
            }
        }
        meshes.add(s.mesh())
    };
    for hall in &maze.halls {
        let m = hall.middle();
        commands.spawn((Here, Mesh3d(beam.clone()), MeshMaterial3d(beam_paint.clone()), Transform::from_translation(flat(m, 0.0)), plain()));
        commands.spawn((Here, Mesh3d(kit.sheet.clone()), MeshMaterial3d(day.clone()), Transform::from_translation(flat(m, HIGH - 0.05)).with_scale(Vec3::new(1.1, 1.0, 1.1)), plain()));
        let mut rim = Shape::default();
        for i in 0..4 {
            let long = if i % 2 == 0 { Vec3::new(0.78, 0.1, 0.14) } else { Vec3::new(0.14, 0.1, 0.78) };
            let to = Quat::from_rotation_y(i as f32 * FRAC_PI_2) * Vec3::new(0.0, 0.0, 0.66);
            rim.block(to - long, to + long, 0.04, 0.42, &|p, _| grime(p, 0.9));
        }
        commands.spawn((Here, Mesh3d(meshes.add(rim.mesh())), MeshMaterial3d(kit.stone[&Stone::Limestone].clone()), Transform::from_translation(flat(m, HIGH - 0.08))));
        commands.spawn((
            Here,
            SpotLight { color: Color::linear_rgb(1.0, 0.80, 0.55), intensity: 900_000.0, range: 9.0, radius: 0.3, outer_angle: 0.85, inner_angle: 0.25, shadow_maps_enabled: false, ..default() },
            Transform::from_translation(flat(m, HIGH - 0.15)).looking_to(Vec3::NEG_Y, Vec3::X),
        ));
    }
    for &(x, z) in &maze.pillars {
        if maze.sanctum.has(cell(x, z)) {
            commands.spawn((Here, prop(&kit, "pillar", Transform::from_xyz(x as f32 * CELL, 0.0, z as f32 * CELL))));
        }
    }
    commands.spawn((Here, crate::altar::Table, prop(&kit, "altar", Transform::from_translation(flat(maze.sanctum.middle(), 0.0)))));

    for t in &maze.things {
        let at = t.cell.middle() + t.off;
        let here = Transform::from_translation(flat(at, 0.0)).with_rotation(Quat::from_rotation_y(t.yaw));
        match t.thing {
            Thing::Brazier => {
                let lit = t.cell == maze.start;
                let flame = commands.spawn((Here, fire(&kit, flat(at, 0.98), if lit { 0.95 } else { 0.0 }, dice.unit()))).id();
                commands.spawn((Here, Brazier { lit, at, flame }, prop(&kit, "brazier", here)));
            }
            Thing::Seal | Thing::GoldScarab => {
                let (item, name, y) = if t.thing == Thing::Seal { (Item::Seal, "seal", 0.75) } else { (Item::Gold, "scarab_gold", 0.55) };
                spawn_item(&mut commands, &kit, item, name, flat(at, y));
            }
            Thing::Jar => {
                commands.spawn((Here, Jar, prop(&kit, "jar", here.with_scale(Vec3::splat(dice.between(0.85, 1.15))))));
            }
            Thing::Spikes => {
                commands.spawn((Here, prop(&kit, "spikes_plate", here)));
                commands.spawn((Here, Spikes { at, since: dice.between(0.0, 3.0), up: 0.0 }, prop(&kit, "spikes", here.with_translation(flat(at, -0.8)))));
            }
            Thing::Scarabs => {
                for i in 0..2 + usize::from(dice.chance(0.4)) {
                    let off = Quat::from_rotation_y(i as f32 * 2.1) * Vec3::X * 0.6;
                    beasts::spawn(&mut commands, &kit, Kind::Scarab, at + Vec2::new(off.x, off.z), t.yaw + i as f32);
                }
            }
            Thing::Cobra => beasts::spawn(&mut commands, &kit, Kind::Cobra, at, t.yaw),
            Thing::King => beasts::spawn(&mut commands, &kit, Kind::King, at, 0.0),
            Thing::Skeleton => {
                commands.spawn((Here, prop(&kit, "skeleton", here)));
            }
            Thing::Statue => {
                let name = if dice.chance(0.5) { "anubis" } else { "pharaoh" };
                commands.spawn((Here, prop(&kit, name, here)));
            }
            Thing::Rubble => {
                commands.spawn((Here, prop(&kit, "rubble", here)));
            }
            Thing::Bat => {
                let up = here.with_translation(flat(at, HIGH - 0.05));
                commands.spawn((Here, Bat { flies: 0.0, to: Vec3::ZERO }, figure(&kit, "bat", "hang", up)));
            }
        }
    }
    for i in 0..3 {
        // Shadows from a fire cost six pictures: only the nearest has them, and only where there is power to spare.
        let shadow_maps_enabled = options.quality == 2 && i == 0;
        commands.spawn((
            Here,
            FireLight { whose: None, part: 0.0 },
            PointLight { color: Color::linear_rgb(1.0, 0.56, 0.25), intensity: 0.0, range: 9.0, radius: 0.12, shadow_maps_enabled, ..default() },
            Transform::default(),
        ));
    }
    let start = maze.start.middle();
    say.big = ["The Hall of Snakes", "The Scarab Maze", "The Royal Tomb"][floor].into();
    say.big_for = 3.5;
    say.tell("Find three golden seals", 6.0);
    let seen = vec![false; (maze.w * maze.h) as usize];
    let king = maze.things.iter().any(|t| t.thing == Thing::King);
    crate::hero::enter(&mut commands, &kit, start, &options);
    let solids = maze
        .things
        .iter()
        .filter_map(|t| {
            let wide = match t.thing {
                Thing::Brazier => 0.36,
                Thing::Statue => 0.72,
                Thing::Rubble => 0.55,
                Thing::Skeleton => 0.4,
                _ => return None,
            };
            Some((t.cell.middle() + t.off, wide))
        })
        .collect();
    commands.insert_resource(Tomb { solids, maze, dice, seals: 0, gold: 0, seen, back: start, wish: Wish::of(floor), open: false, king, changed: 1, walls, fit });
}

pub fn spawn_item(commands: &mut Commands, kit: &Kit, item: Item, name: &str, at: Vec3) {
    commands.spawn((Here, item, Floating(at.y), prop(kit, name, Transform::from_translation(at)))).with_children(|c| {
        c.spawn((Mesh3d(kit.card.clone()), MeshMaterial3d(kit.glow.clone()), Transform::from_scale(Vec3::splat(1.5)), plain()));
    });
}

// ---- what moves in it -----------------------------------------------------------------------------------------------------

fn float(time: Res<Time>, mut all: Query<(&Floating, &mut Transform)>) {
    let t = time.elapsed_secs();
    for (f, mut at) in &mut all {
        at.translation.y = f.0 + 0.07 * (t * 2.1 + at.translation.x).sin();
        at.rotate_y(time.delta_secs() * 1.4);
    }
}

fn slabs(mut commands: Commands, time: Res<Time>, mut all: Query<(Entity, &mut Slab, &mut Transform)>, mut fly: MessageWriter<Fly>, mut dice: Local<Option<Dice>>) {
    let dice = dice.get_or_insert_with(|| Dice::new(5));
    for (e, mut s, mut at) in &mut all {
        if s.wait > 0.0 {
            s.wait -= time.delta_secs();
            continue;
        }
        s.part = (s.part + time.delta_secs() / 2.4).min(1.0);
        let t = smooth(s.part);
        at.translation.y = -(TOP + 0.35) * if s.rises { 1.0 - t } else { t };
        if s.part < 1.0 && dice.chance(time.delta_secs() * 26.0) {
            let along = at.rotation * Vec3::X * dice.between(-1.6, 1.6) + at.rotation * Vec3::Z * if dice.chance(0.5) { 0.3 } else { -0.3 };
            fly.write(Fly(Burst::Dust, Vec3::new(at.translation.x, 0.1, at.translation.z) + along, 1, 0.7));
        }
        if s.part >= 1.0 {
            if s.rises {
                commands.entity(e).remove::<Slab>();
            } else {
                commands.entity(e).despawn();
            }
        }
    }
}
/// A seal was taken.
fn stones_move(commands: &mut Commands, kit: &Kit, tomb: &mut Tomb, near: Vec2) {
    let tomb = &mut *tomb;
    let mut dice = tomb.dice;
    for (i, e) in tomb.maze.shift(Cell::of(near), &mut dice).into_iter().enumerate() {
        let wait = 0.5 + i as f32 * 0.25;
        if tomb.maze.open(e) {
            if let Some(w) = tomb.walls.remove(&e) {
                commands.entity(w).insert(Slab { wait, part: 0.0, rises: false });
            }
        } else {
            let w = wall(commands, kit, &tomb.fit, &mut dice, e);
            let at = place(e);
            commands.entity(w).insert((Slab { wait, part: 0.0, rises: true }, at.with_translation(at.translation - Vec3::Y * (TOP + 0.35))));
            tomb.walls.insert(e, w);
        }
    }
    tomb.dice = dice;
    tomb.changed += 1;
}

fn braziers(
    mut all: Query<(&mut Brazier, &Transform)>,
    mut flames: Query<&mut crate::look::Flame>,
    mut hero: Single<&mut Explorer>,
    mut tomb: ResMut<Tomb>,
    time: Res<Time>,
    mut fly: MessageWriter<Fly>,
    mut hear: MessageWriter<Hear>,
    mut say: ResMut<Say>,
    mut told: Local<bool>,
) {
    for (mut b, at) in &mut all {
        if let Ok(mut f) = flames.get_mut(b.flame) {
            f.size += (if b.lit { 0.95 } else { 0.0 } - f.size) * (time.delta_secs() * 5.0).min(1.0);
        }
        if hero.at.distance(b.at) > 1.75 || hero.dead > 0.0 || !tomb.maze.sees(hero.at, b.at) {
            continue;
        }
        if !b.lit && hero.torch > 0.0 {
            b.lit = true;
            hear.write(Hear::at("ignite", 1.0, b.at));
            fly.write(Fly(Burst::Spark, at.translation + Vec3::Y, 24, 1.4));
            tomb.changed += 1;
            if !*told {
                say.tell("Scarabs shy away from burning braziers. If you fall, you wake up at the last one.", 6.0);
                *told = true;
            }
        }
        if b.lit {
            if hero.torch < 0.6 {
                hear.write(Hear::at("ignite", 0.5, b.at));
            }
            hero.torch = 1.0;
            tomb.back = hero.at;
        }
    }
}

fn items(
    mut commands: Commands,
    kit: Res<Kit>,
    items: Query<(Entity, &Item, &Transform)>,
    mut hero: Single<&mut Explorer>,
    mut tomb: ResMut<Tomb>,
    mut run: ResMut<Run>,
    mut shot: ResMut<Shot>,
    mut fly: MessageWriter<Fly>,
    mut hear: MessageWriter<Hear>,
    mut say: ResMut<Say>,
) {
    for (e, item, at) in &items {
        let flat = Vec2::new(at.translation.x, at.translation.z);
        if hero.at.distance(flat) > 0.95 || hero.dead > 0.0 || (*item == Item::Heart && run.hearts >= MOST_HEARTS) {
            continue;
        }
        commands.entity(e).despawn();
        fly.write(Fly(Burst::Star, at.translation, 16, 1.3));
        match item {
            Item::Gold => {
                run.gold += 1;
                tomb.gold += 1;
                hear.write(Hear::new("coin", 0.9));
            }
            Item::Heart => {
                run.hearts += 1;
                hear.write(Hear::new("heart", 0.9));
            }
            Item::Seal => {
                tomb.seals += 1;
                hero.cheer = 0.9;
                hear.write(Hear::new("seal", 1.0));
                hear.write(Hear::new("rumble", 0.9));
                shot.shake = 0.16;
                stones_move(&mut commands, &kit, &mut tomb, flat);
                let left = SEALS - tomb.seals;
                say.big = "The labyrinth moves!".into();
                say.big_for = 2.6;
                say.tell(
                    match left {
                        0 if tomb.king => "All three seals! But something guards the altar in the north...".into(),
                        0 => "All three seals! The altar in the north is awake.".into(),
                        1 => "One more seal".into(),
                        n => format!("{n} more seals"),
                    },
                    7.0,
                );
            }
        }
    }
}

fn spikes(time: Res<Time>, mut all: Query<(&mut Spikes, &mut Transform)>, hero: Single<&Explorer>, mut hurt: MessageWriter<crate::hero::Hurt>, mut hear: MessageWriter<Hear>) {
    for (mut s, mut at) in &mut all {
        let was = s.since;
        s.since = (s.since + time.delta_secs()) % 3.2;
        let near = hero.at.distance(s.at);
        // Down, a shiver as a warning, up.
        s.up = match s.since {
            t if t < 1.7 => (0.25 - t).max(0.0) / 0.25,
            t if t < 2.2 => 0.10 + 0.03 * (t * 60.0).sin(),
            t => ((t - 2.2) / 0.09).min(1.0),
        };
        if was < 2.2 && s.since >= 2.2 && near < 9.0 {
            hear.write(Hear::at("spike", 0.6, s.at));
        }
        at.translation.y = -0.8 + 0.8 * s.up;
        let inside = (hero.at - s.at).abs().max_element() < 1.12;
        if inside && s.up > 0.6 {
            hurt.write(crate::hero::Hurt(s.at));
        }
    }
}

fn bats(time: Res<Time>, hero: Single<&Explorer>, tomb: Res<Tomb>, mut all: Query<(&mut Bat, &mut Transform, &mut Figure)>, mut hear: MessageWriter<Hear>, mut commands: Commands, ids: Query<Entity, With<Bat>>) {
    for (e, (mut b, mut at, mut f)) in ids.iter().zip(&mut all) {
        let flat = Vec2::new(at.translation.x, at.translation.z);
        if b.flies == 0.0 {
            if hero.at.distance(flat) < 3.6 && tomb.maze.sees(hero.at, flat) {
                b.flies = 0.01;
                f.go("fly", 1.3);
                hear.write(Hear::at("chitter", 0.5, flat));
            }
            continue;
        }
        // Along the corridor, over the player's head and away.
        b.flies += time.delta_secs();
        let here = Cell::of(flat);
        if b.to == Vec3::ZERO || Vec2::new(b.to.x, b.to.z).distance(flat) < 0.5 {
            let away = tomb.maze.ways(here).map(|w| w.1).max_by_key(|c| (c.middle().distance(hero.at) * 10.0) as i32);
            b.to = away.map_or(at.translation, |c| Vec3::new(c.middle().x, 2.5, c.middle().y));
        }
        let to = b.to - at.translation;
        let speed = 5.2 * time.delta_secs();
        let step = to.clamp_length_max(speed);
        at.translation += step + Vec3::Y * (b.flies * 11.0).sin() * 0.018;
        at.translation.y = at.translation.y.min(2.75);
        at.rotation = at.rotation.slerp(Quat::from_rotation_y(to.x.atan2(to.z)), (time.delta_secs() * 8.0).min(1.0));
        if b.flies > 7.0 && !tomb.maze.sees(hero.at, flat) {
            commands.entity(e).despawn();
        }
    }
}

fn door(time: Res<Time>, mut tomb: ResMut<Tomb>, door: Single<&mut Transform, With<Door>>, mut hear: MessageWriter<Hear>, mut shot: ResMut<Shot>, mut fade: ResMut<crate::Fade>, hero: Single<&Explorer>, mut run: ResMut<Run>) {
    let mut at = door.into_inner();
    run.time += time.delta_secs();
    if !tomb.open {
        return;
    }
    if at.translation.y == 0.0 {
        hear.write(Hear::new("door", 1.0));
    }
    if at.translation.y > -3.5 {
        at.translation.y -= time.delta_secs() * 1.1;
        shot.shake = shot.shake.max(0.03);
    }
    // Low enough to step over: now it lets people through.
    let way = tomb.maze.door;
    if at.translation.y < -2.4 && !tomb.maze.open(way) {
        tomb.maze.set(way, true);
    }
    if hero.at.y < -1.0 && !fade.going() {
        if run.floor < 2 {
            run.floor += 1;
            fade.to(Stage::Maze);
        } else {
            fade.to(Stage::Wake);
        }
    }
}

/// Fills in the map: the cell one stands in and whatever is in sight from there.
fn sight(hero: Single<&Explorer>, mut tomb: ResMut<Tomb>, mut last: Local<(u32, Option<Cell>)>) {
    let here = Cell::of(hero.at);
    if !tomb.maze.inside(here) || *last == (tomb.changed, Some(here)) {
        return;
    }
    let mut new = vec![here];
    for side in 0..4 {
        let mut c = here;
        for _ in 0..4 {
            if !tomb.maze.open(c.edge(side)) || !tomb.maze.inside(c.next(side)) {
                break;
            }
            c = c.next(side);
            new.push(c);
        }
    }
    if let Some(h) = tomb.maze.hall_of(here).copied() {
        new.extend(tomb.maze.cells().filter(|&c| h.has(c)));
    }
    for c in new {
        let i = tomb.index(c);
        if !tomb.seen[i] {
            tomb.seen[i] = true;
            tomb.changed += 1;
        }
    }
    *last = (tomb.changed, Some(here));
}

/// Three lights serve all braziers: they burn at those that are near and in sight, so that no light comes through a wall from a
/// corridor nobody has seen.
fn fire_lights(
    time: Res<Time>,
    tomb: Option<Res<Tomb>>,
    hero: Query<&Explorer>,
    eye: Single<&Transform, (With<crate::look::Eye>, Without<FireLight>)>,
    fires: Query<(Entity, &Brazier)>,
    mut lights: Query<(&mut FireLight, &mut PointLight, &mut Transform)>,
) {
    let (Some(tomb), Ok(hero)) = (tomb, hero.single()) else { return };
    let from = Vec2::new(eye.translation.x, eye.translation.z);
    let in_sight = |b: &Brazier| {
        // From two places, or the light would go on and off with every step round a corner.
        b.lit && (hero.at.distance(b.at) < 13.0) && (tomb.maze.sees(hero.at, b.at) || tomb.maze.sees(from, b.at) || hero.at.distance(b.at) < 4.0)
    };
    let mut wanted: Vec<(f32, Entity)> = fires.iter().filter(|f| in_sight(f.1)).map(|(e, b)| (hero.at.distance(b.at), e)).collect();
    wanted.sort_by(|a, b| a.0.total_cmp(&b.0));
    wanted.truncate(3);
    let taken: Vec<Entity> = lights.iter().filter_map(|l| l.0.whose).collect();
    let mut new = wanted.iter().map(|w| w.1).filter(|e| !taken.contains(e)).collect::<Vec<_>>().into_iter();
    let t = time.elapsed_secs();
    for (mut l, mut light, mut at) in &mut lights {
        let on = l.whose.is_some_and(|w| wanted.iter().any(|x| x.1 == w));
        l.part = (l.part + time.delta_secs() * if on { 2.5 } else { -2.5 }).clamp(0.0, 1.0);
        if !on && l.part == 0.0 {
            l.whose = new.next();
        }
        if let Some((e, b)) = l.whose.and_then(|w| fires.get(w).ok()) {
            at.translation = flat(b.at, 1.55);
            light.intensity = 190_000.0 * l.part * flicker(t, e.index_u32() as f32 * 0.37);
        } else {
            light.intensity = 0.0;
        }
    }
}

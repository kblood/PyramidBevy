//! Models, stone and small meshes, loaded once and shared; figures that move.

use bevy::{
    asset::RenderAssetUsages,
    gltf::{GltfMaterialName, GltfMesh},
    image::{ImageAddressMode, ImageFilterMode, ImageLoaderSettings, ImageSampler, ImageSamplerDescriptor},
    light::{NotShadowCaster, NotShadowReceiver},
    mesh::VertexAttributeValues,
    prelude::*,
    render::render_resource::TextureFormat,
    world_serialization::{WorldAsset, WorldAssetRoot, WorldInstanceReady},
};
use std::{collections::HashMap, time::Duration};

pub const MODELS: [&str; 47] = [
    "explorer", "mummy", "cobra", "cobra_king", "scarab", "scarab_gold", "bat", "jar", "brazier", "altar", "sarcophagus", "sarcophagus_lid",
    "pillar", "anubis", "pharaoh", "sconce", "relic_ankh", "relic_eye", "relic_lotus", "relic_sun", "relic_scarab", "relic_feather",
    "relic_sunstone", "seal", "heart", "seal_door", "boulder", "spikes_plate", "spikes", "rubble", "fallen_pillar", "skeleton", "shard_a",
    "shard_b", "shard_c", "pyramid", "portal", "colossus", "sphinx", "palm", "palm_small", "rock_a", "rock_b", "rock_c", "grass", "camel",
    "tent",
];
pub const RELICS: [&str; 7] = ["relic_ankh", "relic_eye", "relic_lotus", "relic_sun", "relic_scarab", "relic_feather", "relic_sunstone"];

pub struct Model {
    gltf: Handle<Gltf>,
    pub scene: Handle<WorldAsset>,
    graph: Handle<AnimationGraph>,
    /// Node and seconds, by name.
    clips: HashMap<Box<str>, (AnimationNodeIndex, f32)>,
    state: Loaded,
}
#[derive(PartialEq, Clone, Copy)]
enum Loaded {
    No,
    Yes,
    Never,
}

/// The kinds of stone, each from three pictures.
#[derive(Clone, Copy, PartialEq, Eq, Hash, Debug)]
pub enum Stone {
    Wall,
    Glyphs,
    Floor,
    Ceiling,
    Trim,
    Sand,
    Limestone,
}
const STONES: [(Stone, &str); 7] = [
    (Stone::Wall, "wall"),
    (Stone::Glyphs, "glyphs"),
    (Stone::Floor, "floor"),
    (Stone::Ceiling, "ceiling"),
    (Stone::Trim, "trim"),
    (Stone::Sand, "sand"),
    (Stone::Limestone, "limestone"),
];

#[derive(Resource)]
pub struct Kit {
    pub models: HashMap<&'static str, Model>,
    pub stone: HashMap<Stone, Handle<StandardMaterial>>,
    /// One for each picture of the burning.
    pub flames: Vec<Handle<Mesh>>,
    pub flame: Handle<StandardMaterial>,
    /// One metre square, looking to +z.
    pub card: Handle<Mesh>,
    /// One metre square, lying.
    pub sheet: Handle<Mesh>,
    pub glow: Handle<StandardMaterial>,
    pub sun: Handle<StandardMaterial>,
    pub star: Handle<StandardMaterial>,
    pub smoke: Handle<StandardMaterial>,
    pub blob: Handle<StandardMaterial>,
    pub clouds: [Handle<StandardMaterial>; 3],
    pub font: Handle<Font>,
    pub papyrus: Handle<Image>,
    pub icons: Handle<Image>,
    pub pictures: [Handle<Image>; 2],
    /// Colour, relief and roughness of plain rock, for the models.
    rock: [Handle<Image>; 3],
    /// Pictures that still have to be made smaller for the distance.
    raw: Vec<Handle<Image>>,
    waits: Vec<Handle<Image>>,
}
impl Kit {
    pub fn seconds(&self, model: &str, clip: &str) -> f32 {
        self.models.get(model).and_then(|m| m.clips.get(clip)).map_or(0.5, |c| c.1)
    }
    /// How much has come in, 0 to 1.
    pub fn part(&self) -> f32 {
        let there = self.models.values().filter(|m| m.state != Loaded::No).count();
        there as f32 / (self.models.len() + self.raw.len() + self.waits.len()) as f32
    }
}

pub struct KitPlugin;
impl Plugin for KitPlugin {
    fn build(&self, app: &mut App) {
        app.add_systems(PreStartup, load).add_systems(Update, (arrive, smaller)).add_observer(ready);
        app.add_systems(PostUpdate, play.before(bevy::app::AnimationSystems));
    }
}

fn load(mut commands: Commands, server: Res<AssetServer>, mut meshes: ResMut<Assets<Mesh>>, mut paints: ResMut<Assets<StandardMaterial>>) {
    let tiled = ImageSampler::Descriptor(ImageSamplerDescriptor {
        address_mode_u: ImageAddressMode::Repeat,
        address_mode_v: ImageAddressMode::Repeat,
        mag_filter: ImageFilterMode::Linear,
        min_filter: ImageFilterMode::Linear,
        mipmap_filter: ImageFilterMode::Linear,
        anisotropy_clamp: 8,
        ..default()
    });
    let mut raw = Vec::new();
    let mut stone = HashMap::new();
    let mut rock = <[Handle<Image>; 3]>::default();
    for (kind, name) in STONES.into_iter().map(|(k, n)| (Some(k), n)).chain([(None, "rock")]) {
        let mut picture = |part: &str, colour: bool| {
            let sampler = tiled.clone();
            let h: Handle<Image> = server
                .load_builder()
                .with_settings(move |s: &mut ImageLoaderSettings| {
                    s.is_srgb = colour;
                    s.sampler = sampler.clone();
                })
                .load(format!("textures/{name}_{part}.jpg"));
            raw.push(h.clone());
            h
        };
        let orm = picture("orm", false);
        let Some(kind) = kind else {
            rock = [picture("color", true), picture("normal", false), orm];
            continue;
        };
        let paint = StandardMaterial {
            base_color_texture: Some(picture("color", true)),
            normal_map_texture: Some(picture("normal", false)),
            metallic_roughness_texture: Some(orm.clone()),
            occlusion_texture: Some(orm),
            perceptual_roughness: 1.0,
            metallic: if matches!(kind, Stone::Glyphs | Stone::Trim) { 1.0 } else { 0.0 },
            reflectance: 0.35,
            ..default()
        };
        stone.insert(kind, paints.add(paint));
    }
    let mut waits = Vec::new();
    let mut card = |name: &str, mode: AlphaMode, [r, g, b]: [f32; 3]| {
        let image: Handle<Image> = server.load(format!("textures/{name}.png"));
        waits.push(image.clone());
        paints.add(StandardMaterial {
            base_color: Color::linear_rgb(r, g, b),
            base_color_texture: Some(image),
            unlit: true,
            alpha_mode: mode,
            double_sided: true,
            cull_mode: None,
            fog_enabled: false,
            ..default()
        })
    };
    let flame = card("flame", AlphaMode::Add, [2.6, 1.9, 1.3]);
    let glow = card("dot", AlphaMode::Add, [0.30, 0.10, 0.02]);
    let sun = card("dot", AlphaMode::Add, [2.6, 1.5, 0.6]);
    let star = card("star", AlphaMode::Add, [3.0; 3]);
    let smoke = card("smoke", AlphaMode::Blend, [0.30, 0.20, 0.13]);
    let blob = card("blob", AlphaMode::Blend, [1.0; 3]);
    let clouds = ["cloud_a", "cloud_b", "cloud_c"].map(|n| card(n, AlphaMode::Blend, [1.35, 1.05, 0.98]));
    let flames = (0..16)
        .map(|i| {
            let (x, y) = ((i % 4) as f32 / 4.0, (i / 4) as f32 / 4.0);
            let mut mesh = Mesh::from(Rectangle::new(1.0, 1.0));
            mesh.insert_attribute(Mesh::ATTRIBUTE_UV_0, vec![[x + 0.248, y + 0.002], [x + 0.002, y + 0.002], [x + 0.002, y + 0.248], [x + 0.248, y + 0.248]]);
            // The foot of the flame is where it stands.
            meshes.add(mesh.translated_by(Vec3::Y * 0.42))
        })
        .collect();
    let models = MODELS
        .into_iter()
        .map(|name| {
            let gltf = server.load(format!("models/{name}.glb"));
            (name, Model { gltf, scene: default(), graph: default(), clips: HashMap::new(), state: Loaded::No })
        })
        .collect();
    let papyrus: Handle<Image> = server.load("textures/papyrus.png");
    let icons: Handle<Image> = server.load("textures/icons.png");
    let pictures = ["pictures/arrival.png", "pictures/dawn.png"].map(|p| server.load(p));
    waits.extend([papyrus.clone(), icons.clone()]);
    waits.extend(pictures.clone());
    commands.insert_resource(Kit {
        models,
        stone,
        flames,
        flame,
        card: meshes.add(Rectangle::new(1.0, 1.0)),
        sheet: meshes.add(Plane3d::default().mesh().size(1.0, 1.0)),
        glow,
        sun,
        rock,
        star,
        smoke,
        blob,
        clouds,
        font: server.load("fonts/LilitaOne-Regular.ttf"),
        papyrus,
        icons,
        pictures,
        raw,
        waits,
    });
}

/// Models that are cut from stone, with how many metres the grain goes before it repeats.
const STONY: [(&str, f32); 20] = [
    ("pyramid", 5.0), ("portal", 2.6), ("colossus", 2.2), ("sphinx", 2.2), ("altar", 1.6), ("sarcophagus", 1.6), ("sarcophagus_lid", 1.6), ("pillar", 1.6),
    ("pharaoh", 1.6), ("anubis", 1.6), ("rubble", 1.4), ("fallen_pillar", 1.6), ("boulder", 2.0), ("seal_door", 2.0), ("rock_a", 2.0), ("rock_b", 2.0),
    ("rock_c", 2.0), ("jar", 0.9), ("spikes_plate", 1.4), ("skeleton", 0.8),
];
/// Lays the grain of the rock over a model from the six sides, for it comes without places on a picture.
fn grain(mesh: &mut Mesh, long: f32) {
    let get = |a| mesh.attribute(a).and_then(|a: &VertexAttributeValues| a.as_float3()).map(<[_]>::to_vec);
    let (Some(places), Some(normals)) = (get(Mesh::ATTRIBUTE_POSITION), get(Mesh::ATTRIBUTE_NORMAL)) else { return };
    let (mut uv, mut along) = (Vec::with_capacity(places.len()), Vec::with_capacity(places.len()));
    for (p, n) in places.into_iter().zip(normals) {
        let (p, n) = (Vec3::from(p), Vec3::from(n));
        let a = n.abs();
        let (right, up) = if a.y >= a.x && a.y >= a.z {
            (Vec3::X, Vec3::NEG_Z * n.y.signum())
        } else if a.x >= a.z {
            (Vec3::NEG_Z * n.x.signum(), Vec3::Y)
        } else {
            (Vec3::X * n.z.signum(), Vec3::Y)
        };
        uv.push([p.dot(right) / long, -p.dot(up) / long]);
        along.push([right.x, right.y, right.z, 1.0]);
    }
    mesh.insert_attribute(Mesh::ATTRIBUTE_UV_0, uv);
    mesh.insert_attribute(Mesh::ATTRIBUTE_TANGENT, along);
}

#[allow(clippy::too_many_arguments)]
fn arrive(
    mut kit: ResMut<Kit>,
    server: Res<AssetServer>,
    gltfs: Res<Assets<Gltf>>,
    parts: Res<Assets<GltfMesh>>,
    clips: Res<Assets<AnimationClip>>,
    mut graphs: ResMut<Assets<AnimationGraph>>,
    mut meshes: ResMut<Assets<Mesh>>,
    mut paints: ResMut<Assets<StandardMaterial>>,
) {
    if kit.models.values().all(|m| m.state != Loaded::No) {
        return;
    }
    let rock = kit.rock.clone();
    for (name, model) in &mut kit.models {
        if model.state != Loaded::No {
            continue;
        }
        if server.load_state(&model.gltf).is_failed() {
            warn!("no model {name}");
            model.state = Loaded::Never;
        } else if server.is_loaded_with_dependencies(&model.gltf)
            && let Some(gltf) = gltfs.get(&model.gltf)
        {
            model.state = Loaded::Yes;
            if let Some((_, long)) = STONY.iter().find(|s| s.0 == *name) {
                for part in gltf.meshes.iter().filter_map(|m| parts.get(m)).flat_map(|m| &m.primitives) {
                    if let Some(mut mesh) = meshes.get_mut(&part.mesh) {
                        grain(&mut mesh, *long);
                    }
                }
                if let Some(mut paint) = server.get_handle(format!("models/{name}.glb#Material0/std")).and_then(|h| paints.get_mut(&h)) {
                    let [colour, relief, rough] = rock.clone();
                    paint.base_color_texture = Some(colour);
                    paint.normal_map_texture = Some(relief);
                    (paint.metallic_roughness_texture, paint.occlusion_texture) = (Some(rough.clone()), Some(rough));
                    paint.perceptual_roughness = 1.0;
                }
            }
            model.scene = gltf.scenes.first().cloned().unwrap_or_default();
            let mut graph = AnimationGraph::new();
            let root = graph.root;
            for (name, clip) in &gltf.named_animations {
                let seconds = clips.get(clip).map_or(1.0, AnimationClip::duration);
                model.clips.insert(name.clone(), (graph.add_clip(clip.clone(), 1.0, root), seconds));
            }
            model.graph = graphs.add(graph);
        }
    }
}

/// Bevy shows a picture from a file only in its full size, and stone in the distance would flicker. So each gets its smaller copies here,
/// one picture in a frame.
fn smaller(mut kit: ResMut<Kit>, server: Res<AssetServer>, mut images: ResMut<Assets<Image>>) {
    if kit.raw.is_empty() && kit.waits.is_empty() {
        return;
    }
    kit.waits.retain(|h| !server.is_loaded(h) && !server.load_state(h).is_failed());
    kit.raw.retain(|h| !server.load_state(h).is_failed());
    let Some(i) = kit.raw.iter().position(|h| images.contains(h)) else { return };
    let handle = kit.raw.swap_remove(i);
    let Some(mut image) = images.get_mut(&handle) else { return };
    let size = image.size();
    let four = matches!(image.texture_descriptor.format, TextureFormat::Rgba8Unorm | TextureFormat::Rgba8UnormSrgb);
    let Some(data) = image.data.as_mut().filter(|_| four && size.x.is_power_of_two() && size.y.is_power_of_two()) else {
        warn!("a picture of {size} stays as it is");
        return;
    };
    let (mut w, mut h, mut from, mut levels) = (size.x as usize, size.y as usize, 0, 1);
    while w > 1 || h > 1 {
        let (nw, nh) = ((w / 2).max(1), (h / 2).max(1));
        let to = data.len();
        data.reserve(nw * nh * 4);
        for y in 0..nh {
            for x in 0..nw {
                let (x1, y1) = ((x * 2 + 1).min(w - 1), (y * 2 + 1).min(h - 1));
                for c in 0..4 {
                    let at = |x: usize, y: usize| u32::from(data[from + (y * w + x) * 4 + c]);
                    let sum = at(x * 2 % w, y * 2 % h) + at(x1, y * 2 % h) + at(x * 2 % w, y1) + at(x1, y1);
                    data.push(((sum + 2) / 4) as u8);
                }
            }
        }
        (w, h, from) = (nw, nh, to);
        levels += 1;
    }
    image.texture_descriptor.mip_level_count = levels;
    // The card has it now, and nobody else reads it.
    image.asset_usage = RenderAssetUsages::RENDER_WORLD;
}

// ---- figures ------------------------------------------------------------------------------------------------------------

/// A model on the stage. The clip in `base` goes round until another is wanted; one in `act` is played once over it.
#[derive(Component)]
pub struct Figure {
    pub model: &'static str,
    pub base: &'static str,
    pub rate: f32,
    act: Option<(&'static str, f32)>,
    /// Stays at the end of the act.
    hold: bool,
    fresh: bool,
    player: Option<Entity>,
    now: &'static str,
    /// Bones by name.
    pub bones: HashMap<String, Entity>,
    pub ready: bool,
    seed: f32,
}
impl Figure {
    pub fn new(model: &'static str, base: &'static str) -> Self {
        Self { model, base, rate: 1.0, act: None, hold: false, fresh: false, player: None, now: "", bones: HashMap::new(), ready: false, seed: 0.0 }
    }
    pub fn at_random(mut self, seed: f32) -> Self {
        self.seed = seed;
        self
    }
    pub fn go(&mut self, base: &'static str, rate: f32) {
        (self.base, self.rate) = (base, rate);
    }
    pub fn act(&mut self, clip: &'static str) {
        (self.act, self.hold, self.fresh) = (Some((clip, 0.0)), false, true);
    }
    /// Plays it once and stays as it ends.
    pub fn end_in(&mut self, clip: &'static str) {
        (self.act, self.hold, self.fresh) = (Some((clip, 0.0)), true, true);
    }
    pub fn free(&mut self) {
        (self.act, self.hold) = (None, false);
    }
    /// The act that is on, and since when.
    pub fn acting(&self) -> Option<(&'static str, f32)> {
        self.act
    }
}
/// No shadow falls from it and it takes none: what is unlit, or lies flat.
pub fn plain() -> (NotShadowCaster, NotShadowReceiver) {
    (NotShadowCaster, NotShadowReceiver)
}
/// A thing without bones that move.
pub fn prop(kit: &Kit, name: &str, at: Transform) -> impl Bundle {
    (WorldAssetRoot(kit.models.get(name).map(|m| m.scene.clone()).unwrap_or_default()), at, Visibility::default())
}
pub fn figure(kit: &Kit, name: &'static str, base: &'static str, at: Transform) -> impl Bundle {
    (prop(kit, name, at), Figure::new(name, base))
}

fn ready(
    done: On<WorldInstanceReady>,
    mut commands: Commands,
    kit: Res<Kit>,
    mut figures: Query<&mut Figure>,
    children: Query<&Children>,
    names: Query<&Name>,
    players: Query<(), With<AnimationPlayer>>,
    painted: Query<&GltfMaterialName>,
) {
    let mut figure = figures.get_mut(done.entity).ok();
    for e in children.iter_descendants(done.entity) {
        if painted.get(e).is_ok_and(|n| n.0.starts_with("glow")) {
            commands.entity(e).insert(NotShadowCaster);
        }
        let Some(figure) = &mut figure else { continue };
        if let Ok(name) = names.get(e) {
            figure.bones.insert(name.as_str().to_owned(), e);
        }
        if players.contains(e) {
            figure.player = Some(e);
            if let Some(model) = kit.models.get(figure.model) {
                commands.entity(e).insert((AnimationGraphHandle(model.graph.clone()), AnimationTransitions::new()));
            }
        }
        figure.ready = true;
    }
}

fn play(time: Res<Time>, kit: Res<Kit>, mut figures: Query<&mut Figure>, mut players: Query<(&mut AnimationPlayer, &mut AnimationTransitions)>) {
    for mut f in &mut figures {
        let f = &mut *f;
        let Some(model) = kit.models.get(f.model) else { continue };
        let long = |clip: &str| model.clips.get(clip).map(|c| c.1);
        if let Some((clip, since)) = &mut f.act {
            if !f.fresh {
                *since += time.delta_secs();
            }
            let over = long(clip).is_none_or(|l| *since >= l);
            if over && !f.hold {
                f.act = None;
            }
        }
        let Some((mut player, mut change)) = f.player.and_then(|p| players.get_mut(p).ok()) else { continue };
        let clip = f.act.map_or(f.base, |a| a.0);
        let new = clip != f.now || (f.fresh && f.act.is_some());
        f.fresh = false;
        if !new {
            if f.act.is_none()
                && let Some(&(node, _)) = model.clips.get(clip)
                && let Some(a) = player.animation_mut(node)
                && a.speed() != f.rate
            {
                a.set_speed(f.rate);
            }
            continue;
        }
        let Some(&(node, seconds)) = model.clips.get(clip) else { continue };
        let first = f.now.is_empty();
        f.now = clip;
        let blend = if first { 0.001 } else if f.act.is_some() { 0.09 } else { 0.2 };
        let a = change.play(&mut player, node, Duration::from_secs_f32(blend));
        a.replay();
        if f.act.is_some() {
            a.set_speed(1.0);
        } else {
            a.repeat().set_speed(f.rate);
            if first {
                a.seek_to(f.seed.fract().abs() * seconds);
            }
        }
    }
}

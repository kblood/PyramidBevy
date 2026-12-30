#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]
//! Without arguments it opens a window. `--smoke --play <script> [--out <dir>] [--size <w>x<h>] [--quality <0..2>]` plays by itself
//! without window and sound and writes pictures; see `bot.rs`.

use bevy::{
    app::ScheduleRunnerPlugin,
    asset::RenderAssetUsages,
    audio::{AudioPlugin, AudioSource},
    prelude::*,
    render::render_resource::{TextureFormat, TextureUsages},
    window::{ExitCondition, WindowResolution},
    winit::WinitPlugin,
};
use pyramid::{Screen, Stage, Start, TITLE, add_game, bot, save::Forget, sound::Silent};
use std::time::Duration;

fn main() -> AppExit {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let value = |name: &str| args.iter().position(|a| a == name).and_then(|i| args.get(i + 1));
    let smoke = args.iter().any(|a| a == "--smoke");
    let size = value("--size").and_then(|s| s.split_once('x')).and_then(|(w, h)| Some(UVec2::new(w.parse().ok()?, h.parse().ok()?)));
    let size = size.unwrap_or(UVec2::new(1600, 900));

    let mut app = App::new();
    let engine = DefaultPlugins.set(AssetPlugin { file_path: assets(), meta_check: bevy::asset::AssetMetaCheck::Never, ..default() });
    if smoke {
        app.add_plugins((
            engine
                .set(WindowPlugin { primary_window: None, exit_condition: ExitCondition::DontExit, ..default() })
                .disable::<WinitPlugin>()
                // Nobody shall hear a test.
                .disable::<AudioPlugin>(),
            ScheduleRunnerPlugin::run_loop(Duration::ZERO),
        ));
        app.init_asset::<AudioSource>().insert_resource(Silent).insert_resource(Forget);
        let mut image = Image::new_target_texture(size.x, size.y, TextureFormat::Rgba8UnormSrgb, None);
        image.texture_descriptor.usage |= TextureUsages::COPY_SRC;
        image.asset_usage = RenderAssetUsages::all();
        let image = app.world_mut().resource_mut::<Assets<Image>>().add(image);
        app.insert_resource(Screen { image: Some(image), size });
    } else {
        let window = Window {
            title: TITLE.into(),
            resolution: WindowResolution::new(size.x, size.y),
            canvas: Some("#game".into()),
            fit_canvas_to_parent: true,
            prevent_default_event_handling: true,
            ..default()
        };
        app.add_plugins(engine.set(WindowPlugin { primary_window: Some(window), ..default() }));
        app.insert_resource(Screen { image: None, size });
    }
    app.insert_resource(Start(first()));
    add_game(&mut app);
    if smoke {
        bot::add(&mut app, &args);
    }
    app.run()
}

/// The page's address can name another beginning, as in `?from=dawn`: tools/web-shaders.mjs looks at every stage.
#[cfg(target_family = "wasm")]
fn first() -> Stage {
    let asked = web_sys::window().and_then(|w| w.location().search().ok()).unwrap_or_default();
    asked.trim_start_matches('?').split('&').find_map(|p| p.strip_prefix("from=")).map_or(Stage::Title, Stage::named)
}
#[cfg(not(target_family = "wasm"))]
fn first() -> Stage {
    Stage::Title
}
#[cfg(target_family = "wasm")]
fn assets() -> String {
    "assets".into()
}
/// Next to the program, in the source tree, or in the working folder.
#[cfg(not(target_family = "wasm"))]
fn assets() -> String {
    use std::path::PathBuf;
    let exe = std::env::current_exe().ok().and_then(|p| Some(p.parent()?.join("assets")));
    let tree = std::env::var_os("CARGO_MANIFEST_DIR").map(|p| PathBuf::from(p).join("assets"));
    let here = std::env::current_dir().ok().map(|p| p.join("assets"));
    let found = [exe, tree, here].into_iter().flatten().find(|p| p.join("models").is_dir());
    found.map_or_else(|| "assets".into(), |p| p.to_string_lossy().into_owned())
}

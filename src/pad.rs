//! What the player wants, whatever it comes from: mouse, keys, gamepad, or the walker of the tests.

use crate::Stage;
use bevy::{
    input::mouse::AccumulatedMouseMotion,
    prelude::*,
    window::{CursorGrabMode, CursorOptions, PrimaryWindow},
};

#[derive(Resource, Default, Debug, Clone)]
pub struct Pad {
    /// x to the right, y forward; at most 1 long.
    pub go: Vec2,
    /// Radians in this frame: x to the right, y up.
    pub look: Vec2,
    pub swing: bool,
    pub jump: bool,
    pub ok: bool,
    pub back: bool,
    pub map: bool,
    /// One step in a menu or on the altar; y up.
    pub step: IVec2,
    /// In parts of the picture, from the upper left.
    pub cursor: Vec2,
    /// The mouse moved in this frame: it leads, not the keys.
    pub moused: bool,
    pub click: bool,
    pub held: bool,
    /// Whoever plays without a person; nothing else is read then.
    pub driven: bool,
    /// The last thing used was a gamepad.
    pub gamepad: bool,
}
/// The mouse turns the camera and its arrow is away.
#[derive(Resource, Default, PartialEq)]
pub struct Grab(pub bool);

#[derive(SystemSet, Clone, Debug, PartialEq, Eq, Hash)]
pub struct PadSet;
pub struct PadPlugin;
impl Plugin for PadPlugin {
    fn build(&self, app: &mut App) {
        app.init_resource::<Pad>().init_resource::<Grab>().add_systems(PreUpdate, read.after(bevy::input::InputSystems).in_set(PadSet));
        app.add_systems(PostUpdate, grab.run_if(resource_exists_and_changed::<Grab>.or_else(input_clicked)));
    }
}
fn input_clicked(mouse: Res<ButtonInput<MouseButton>>, stage: Res<State<Stage>>) -> bool {
    mouse.just_pressed(MouseButton::Left) && *stage.get() == Stage::Maze
}

fn read(
    mut pad: ResMut<Pad>,
    keys: Res<ButtonInput<KeyCode>>,
    mouse: Res<ButtonInput<MouseButton>>,
    motion: Res<AccumulatedMouseMotion>,
    pads: Query<&Gamepad>,
    window: Query<&Window, With<PrimaryWindow>>,
    grab: Res<Grab>,
    options: Res<crate::save::Options>,
    time: Res<Time<Real>>,
    mut stick_was: Local<IVec2>,
) {
    if pad.driven {
        return;
    }
    let was = pad.cursor;
    let mut new = Pad { cursor: was, gamepad: pad.gamepad, ..default() };
    let key = |k: &[KeyCode]| keys.any_pressed(k.iter().copied());
    let hit = |k: &[KeyCode]| keys.any_just_pressed(k.iter().copied());
    use KeyCode::*;
    let axis = |more: bool, less: bool| f32::from(more) - f32::from(less);
    new.go = Vec2::new(axis(key(&[KeyD]), key(&[KeyA])), axis(key(&[KeyW, ArrowUp]) || (grab.0 && mouse.pressed(MouseButton::Right)), key(&[KeyS, ArrowDown])));
    let dt = time.delta_secs().min(0.05);
    new.look.x = axis(key(&[ArrowRight, KeyE]), key(&[ArrowLeft, KeyQ])) * 2.6 * dt;
    if grab.0 {
        new.look += Vec2::new(motion.delta.x, -motion.delta.y) * 0.0024 * options.mouse;
    }
    new.click = mouse.just_pressed(MouseButton::Left);
    new.held = mouse.pressed(MouseButton::Left);
    new.swing = new.click || hit(&[Space]);
    new.jump = mouse.any_just_pressed([MouseButton::Left, MouseButton::Right]) || hit(&[Space, KeyW, ArrowUp]);
    new.ok = hit(&[Space, Enter, NumpadEnter]);
    new.back = hit(&[Escape]);
    new.map = key(&[Tab, KeyM]);
    let one = |more: bool, less: bool| i32::from(more) - i32::from(less);
    new.step = IVec2::new(one(hit(&[ArrowRight, KeyD]), hit(&[ArrowLeft, KeyA])), one(hit(&[ArrowUp, KeyW]), hit(&[ArrowDown, KeyS])));
    if let Ok(window) = window.single()
        && let Some(at) = window.cursor_position()
    {
        new.cursor = at / window.size();
        new.moused = new.cursor.distance(was) > 0.0005;
    }
    if keys.get_just_pressed().next().is_some() || new.click || new.moused || (grab.0 && motion.delta != Vec2::ZERO) {
        new.gamepad = false;
    }
    let mut stick = IVec2::ZERO;
    for p in &pads {
        let left = p.left_stick();
        let right = p.right_stick();
        if left.length() > 0.2 {
            new.go += left;
        }
        if right.length() > 0.15 {
            new.look += Vec2::new(right.x, right.y * 0.7) * 2.9 * dt;
        }
        use GamepadButton as B;
        let on = |b: B| p.just_pressed(b);
        new.swing |= on(B::RightTrigger2) || on(B::West) || on(B::RightTrigger) || on(B::South);
        new.jump |= on(B::South);
        new.ok |= on(B::South);
        new.back |= on(B::Start) || on(B::East);
        new.map |= p.pressed(B::Select) || p.pressed(B::North);
        new.step += IVec2::new(one(on(B::DPadRight), on(B::DPadLeft)), one(on(B::DPadUp), on(B::DPadDown)));
        if left.length() > 0.6 {
            stick = if left.x.abs() > left.y.abs() { IVec2::new(left.x.signum() as i32, 0) } else { IVec2::new(0, left.y.signum() as i32) };
        }
        new.gamepad |= p.get_just_pressed().next().is_some() || stick != IVec2::ZERO;
    }
    if stick != *stick_was {
        *stick_was = stick;
        new.step += stick;
    }
    new.go = new.go.clamp_length_max(1.0);
    *pad = new;
}

fn grab(grab: Res<Grab>, mut cursor: Query<&mut CursorOptions, With<PrimaryWindow>>) {
    for mut c in &mut cursor {
        c.visible = !grab.0;
        c.grab_mode = match (grab.0, cfg!(windows)) {
            (false, _) => CursorGrabMode::None,
            (true, true) => CursorGrabMode::Confined,
            (true, false) => CursorGrabMode::Locked,
        };
    }
}

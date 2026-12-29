//! Plays by itself, through [`Pad`] like everybody else, and takes pictures. For tests: `--smoke --play <what>`.
//!
//! `all` goes the whole way from the title to the dawn. `shots` looks at every stage for a moment. `rush` plays Relic Rush.
//! Time goes in equal steps, so a run is always the same. It ends with an error if it does not get there.

use crate::{
    Fade, Hold, Screen, Stage, Start,
    altar::{Play, Use},
    beasts::Beast,
    escape::{Bar, Flight},
    hero::{Explorer, Orbit, turn},
    kit::Kit,
    maze::{Cell, SEALS},
    pad::{Pad, PadSet},
    save::Options,
    scenes::Show,
    tomb::{Item, Run, Tomb},
};
use bevy::{
    prelude::*,
    render::view::screenshot::{Screenshot, save_to_disk},
    time::TimeUpdateStrategy,
};
use std::{
    path::PathBuf,
    time::{Duration, Instant},
};

#[derive(Resource)]
struct Bot {
    play: String,
    out: PathBuf,
    frame: u32,
    /// Frames in this stage.
    here: u32,
    stage: Stage,
    shots: u32,
    ends: Option<u32>,
    limit: u32,
    stops: Option<Stage>,
    every: u32,
    /// Where it was a second ago, and for how long it hangs.
    was: Vec2,
    hangs: u32,
    steps: Vec<u32>,
    said: u32,
    /// Milliseconds of each frame of this stage.
    took: Vec<f32>,
    /// The clock of the wall; that of the game goes in equal steps.
    clock: Instant,
}

const RATE: u32 = 30;

pub fn add(app: &mut App, args: &[String]) {
    let value = |name: &str| args.iter().position(|a| a == name).and_then(|i| args.get(i + 1)).cloned();
    let play = value("--play").unwrap_or_else(|| "shots".into());
    let out = PathBuf::from(value("--out").unwrap_or_else(|| "shots".into()));
    let _ = std::fs::create_dir_all(&out);
    let stage = |s: &str| match s {
        "arrival" => Stage::Arrival,
        "maze" => Stage::Maze,
        "wake" => Stage::Wake,
        "escape" => Stage::Escape,
        "dawn" => Stage::Dawn,
        "rush" => Stage::Rush,
        "gallery" => Stage::Gallery,
        _ => Stage::Title,
    };
    app.insert_resource(TimeUpdateStrategy::ManualDuration(Duration::from_secs(1) / RATE));
    app.insert_resource(Start(value("--from").map_or(Stage::Title, |s| stage(&s))));
    let number = |name: &str, or: u32| value(name).and_then(|v| v.parse().ok()).unwrap_or(or);
    let bot = Bot {
        play,
        out,
        frame: 0,
        here: 0,
        stage: Stage::Load,
        shots: 0,
        ends: None,
        limit: number("--limit", 1500) * RATE,
        stops: value("--until").map(|s| stage(&s)),
        every: number("--every", 0) * RATE / 10,
        was: Vec2::ZERO,
        hangs: 0,
        steps: value("--at").map(|v| v.split(',').filter_map(|n| n.parse::<f32>().ok()).map(|s| (s * RATE as f32) as u32).collect()).unwrap_or_default(),
        said: 0,
        took: Vec::new(),
        clock: Instant::now(),
    };
    let mut options = app.world_mut().resource_mut::<Options>();
    options.quality = number("--quality", 2).min(2) as u8;
    options.dawn = args.iter().any(|a| a == "--dawn");
    let mut run = app.world_mut().resource_mut::<Run>();
    run.floor = number("--floor", 0).min(2) as usize;
    run.seed = u64::from(number("--seed", 7));
    app.insert_resource(bot).add_systems(PreUpdate, drive.after(PadSet).before(crate::hud::MenuSet)).add_systems(Last, watch);
}

/// How long the game takes to be there; counted only when everything has come in.
fn watch(mut commands: Commands, mut bot: ResMut<Bot>, kit: Res<Kit>, stage: Res<State<Stage>>, screen: Res<Screen>, run: Res<Run>, tomb: Option<Res<Tomb>>, fade: Res<Fade>, hold: Res<Hold>, mut exit: MessageWriter<AppExit>) {
    if kit.part() < 1.0 {
        // Files come in real time.
        std::thread::sleep(Duration::from_millis(5));
        if bot.clock.elapsed().as_secs() > 240 {
            error!("still loading: {:.2}", kit.part());
            exit.write(AppExit::error());
        }
        return;
    }
    if hold.on {
        // The shaders are made in real time too.
        std::thread::sleep(Duration::from_millis(5));
        return;
    }
    bot.frame += 1;
    bot.here += 1;
    let now = *stage.get();
    let ms = bot.clock.elapsed().as_secs_f32() * 1000.0;
    bot.took.push(ms);
    bot.clock = Instant::now();
    let pace = |bot: &mut Bot| {
        bot.took.sort_by(f32::total_cmp);
        let n = bot.took.len();
        println!("           {:?}: {n} frames, ms: half {:.1}, nine of ten {:.1}, worst {:.0}", bot.stage, bot.took[n / 2], bot.took[n * 9 / 10], bot.took[n - 1]);
        bot.took.clear();
    };
    if now != bot.stage {
        pace(&mut bot);
        println!("{:7.1} s  {now:?}  floor {} hearts {} gold {} falls {}", bot.frame as f32 / RATE as f32, run.floor, run.hearts, run.gold, run.falls);
        (bot.stage, bot.here) = (now, 0);
        if Some(now) == bot.stops {
            bot.ends = Some(bot.frame + 3 * RATE);
        }
    }
    if let Some(t) = &tomb
        && now == Stage::Maze
        && t.changed != bot.said
    {
        bot.said = t.changed;
        println!("{:7.1} s    seals {} king {} open {} falls {}", bot.frame as f32 / RATE as f32, t.seals, t.king, t.open, run.falls);
    }
    let due = match bot.play.as_str() {
        "all" => bot.every > 0 && bot.here % bot.every == bot.every / 2 || bot.every == 0 && [45, 150, 330].contains(&bot.here),
        _ => bot.steps.contains(&bot.here) || bot.every > 0 && bot.here > 20 && bot.here % bot.every == 0,
    };
    if due && fade.dark < 0.6 && now != Stage::Between && now != Stage::Load
        && let Some(image) = &screen.image
    {
        bot.shots += 1;
        let name = bot.out.join(format!("{:03}-{now:?}{}-{:05}.png", bot.shots, if now == Stage::Maze { run.floor.to_string() } else { String::new() }, bot.here));
        commands.spawn(Screenshot::image(image.clone())).observe(save_to_disk(name));
    }
    match bot.ends {
        Some(e) if bot.frame > e => {
            pace(&mut bot);
            exit.write(AppExit::Success);
        }
        None if bot.frame > bot.limit => {
            if bot.stops.is_some() {
                error!("not there in time: {now:?}, floor {}", run.floor);
                exit.write(AppExit::error());
            } else {
                pace(&mut bot);
                exit.write(AppExit::Success);
            }
        }
        _ => {}
    }
}

fn drive(
    mut pad: ResMut<Pad>,
    mut bot: ResMut<Bot>,
    stage: Res<State<Stage>>,
    fade: Res<Fade>,
    tomb: Option<Res<Tomb>>,
    play: Option<Res<Play>>,
    flight: Option<Res<Flight>>,
    on: Res<Use>,
    hero: Query<&Explorer>,
    beasts: Query<&Beast>,
    items: Query<(&Item, &GlobalTransform)>,
    orbit: Res<Orbit>,
    mut show: ResMut<Show>,
    hold: Res<Hold>,
) {
    let mut new = Pad { driven: true, cursor: Vec2::splat(0.5), ..default() };
    if hold.on {
        *pad = new;
        return;
    }
    let here = bot.here;
    let whole = bot.play == "all";
    // Presses are apart from each other.
    let beat = |n: u32| here % n == n - 1;
    match stage.get() {
        _ if fade.going() || fade.dark > 0.5 => {}
        Stage::Title => new.ok = whole && here == 60,
        // The films are watched to their end.
        Stage::Gallery => {
            if beat(60) && here < 60 * 14 {
                new.step.x = 1;
            }
            let _ = &mut show;
        }
        Stage::Maze => {
            if let (Some(t), Some(h)) = (&tomb, hero.iter().next()) {
                if on.0 {
                    if let Some(p) = &play {
                        lay(p, &mut new, beat(4));
                    }
                } else if bot.play != "still" {
                    walk(&mut bot, t, h, &beasts, &items, &orbit, &mut new, beat(14));
                }
            }
        }
        Stage::Rush => {
            if let Some(p) = &play {
                lay(p, &mut new, beat(4));
            }
        }
        Stage::Escape => {
            if let Some(f) = &flight {
                run(f, &mut new);
            }
        }
        _ => {}
    }
    *pad = new;
}

/// The stones that fit: goes there with the keys, takes the first, pushes it to the second.
fn lay(p: &Play, pad: &mut Pad, beat: bool) {
    if !p.quiet() || !beat {
        return;
    }
    let Some((a, b)) = p.board.a_move() else { return };
    let way = |from: (usize, usize), to: (usize, usize)| {
        let (dx, dy) = (to.0 as i32 - from.0 as i32, to.1 as i32 - from.1 as i32);
        if dx != 0 { IVec2::new(dx.signum(), 0) } else { IVec2::new(0, -dy.signum()) }
    };
    if p.at != a {
        pad.step = way(p.at, a);
    } else if p.chosen != Some(a) {
        pad.ok = true;
    } else {
        pad.step = way(a, b);
    }
}

fn walk(bot: &mut Bot, t: &Tomb, h: &Explorer, beasts: &Query<&Beast>, items: &Query<(&Item, &GlobalTransform)>, orbit: &Orbit, pad: &mut Pad, beat: bool) {
    if h.dead > 0.0 {
        return;
    }
    let cell = Cell::of(h.at);
    let far = t.maze.distances(cell);
    let steps = |at: Vec2| far.get(t.index(Cell::of(at))).copied().unwrap_or(9999);
    let foe = beasts.iter().filter(|b| b.life > 0 && b.at.distance(h.at) < 3.2 + b.kind.wide() && t.maze.sees(h.at, b.at)).min_by(|a, b| a.at.distance(h.at).total_cmp(&b.at.distance(h.at)));
    let goal = if t.open {
        // Out through the door in the north.
        if t.maze.sanctum.has(cell) { t.maze.door.middle() - Vec2::Y * 1.4 } else { t.maze.door.middle() + Vec2::Y * 1.8 }
    } else if t.seals < SEALS {
        items.iter().filter(|i| *i.0 == Item::Seal).map(|i| Vec2::new(i.1.translation().x, i.1.translation().z)).min_by_key(|at| steps(*at)).unwrap_or(h.at)
    } else if t.king
        && let Some(k) = beasts.iter().filter(|b| b.life > 0).max_by(|a, b| a.kind.wide().total_cmp(&b.kind.wide()))
    {
        k.at
    } else {
        t.altar() + Vec2::Y * 1.35
    };
    let to = Cell::of(goal);
    let mut next = if to == cell || !t.maze.inside(to) || t.maze.sanctum.has(cell) && t.maze.sanctum.has(to) { goal } else { t.maze.path(cell, to).first().map_or(goal, |c| c.middle()) };
    // Round the altar, not through it.
    let a = t.altar();
    if t.maze.sanctum.has(cell) && t.open && h.at.y > a.y - 1.2 {
        let side = if h.at.x >= a.x { 1.0 } else { -1.0 };
        next = if (h.at.x - a.x).abs() < 1.3 && h.at.y > a.y - 0.9 { Vec2::new(a.x + side * 1.6, h.at.y) } else { Vec2::new(a.x + side * 1.6, a.y - 1.6) };
    }
    if t.maze.sanctum.has(cell) && !t.open {
        let d = next - h.at;
        let on = (a - h.at).dot(d) / d.length_squared().max(0.01);
        if on > 0.0 && on < 1.0 && (h.at + d * on).distance(a) < 1.25 {
            let away = (h.at - a).normalize_or(Vec2::Y);
            let round = if away.perp_dot(d) < 0.0 { Vec2::new(away.y, -away.x) } else { Vec2::new(-away.y, away.x) };
            next = a + (away + round).normalize() * 1.9;
        }
    }
    // Through the middle of an opening, not along its side.
    let ahead = (Cell::of(next).middle() - cell.middle()).normalize_or_zero();
    if (h.at - cell.middle()).perp_dot(ahead).abs() > 0.6 && !t.maze.sanctum.has(cell) {
        next = cell.middle();
    }
    let mut to = next - h.at;
    if let Some(b) = foe {
        let d = b.at - h.at;
        if d.length() < 2.1 + b.kind.wide() {
            to = if d.length() < 1.2 { d * 0.01 } else { d };
            pad.swing = beat;
            if b.kind == crate::beasts::Kind::King && b.warns() {
                (to, pad.swing) = (-d, false);
            }
            // Swings go where one looks: the camera comes round to it.
        }
    }
    // Who hangs somewhere goes aside for a moment.
    if bot.here % RATE == 0 {
        bot.hangs = if h.at.distance(bot.was) < 0.5 { bot.hangs + 1 } else { 0 };
        bot.was = h.at;
        if bot.hangs > 0 && bot.hangs % 10 == 0 {
            println!("hangs at {:?} {cell:?}, wants {goal:?}, next {next:?}, seals {}", h.at, t.seals);
        }
    }
    if bot.hangs > 2 && bot.here / RATE % 3 == 0 {
        to = cell.middle() - h.at;
    }
    let near_altar = !t.open && t.seals >= SEALS && !t.king && h.at.distance(a) < 1.8;
    if near_altar {
        pad.ok = beat;
        return;
    }
    if to.length() < 0.05 {
        return;
    }
    let yaw = to.x.atan2(to.y);
    pad.look.x = -(turn(orbit.yaw, yaw) * 0.12).clamp(-0.12, 0.12);
    let (ahead, right) = (crate::hero::forward(orbit.yaw), { let f = crate::hero::forward(orbit.yaw); Vec2::new(-f.y, f.x) });
    let d = to.normalize();
    pad.go = Vec2::new(d.dot(right), d.dot(ahead));
}

fn run(f: &Flight, pad: &mut Pad) {
    let mut want = 0.0f32;
    for &(at, bar) in f.course.iter().rev() {
        let d = at - f.z;
        match bar {
            Bar::Pit(l, r, long) if r - l < 6.0 && d > -long - 0.5 && d < 11.0 => want = if l + r > 0.0 { -2.0 } else { 2.0 },
            Bar::Heap(x) if d > -0.9 && d < 9.0 => {
                // Two heaps side by side leave the other side free.
                let side = f.course.iter().filter(|c| (c.0 - at).abs() < 0.1).filter_map(|c| if let Bar::Heap(x) = c.1 { Some(x) } else { None }).sum::<f32>();
                want = if side > 0.0 || side == 0.0 && x > 0.0 { -1.5 } else { 1.5 };
            }
            Bar::Pit(l, r, _) if r - l > 6.0 && d > 0.0 && d < 1.0 => pad.jump = true,
            Bar::Pillar if d > 0.0 && d < 1.9 => pad.jump = true,
            _ => {}
        }
    }
    pad.go.x = ((want - f.x) * 1.5).clamp(-1.0, 1.0);
}

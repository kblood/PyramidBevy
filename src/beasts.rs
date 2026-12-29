//! Cobras patrol, rear up as a warning and strike; scarabs hunt in the dark and shy away from burning braziers; the great cobra guards
//! the last altar.

use crate::{
    Here, Say, Stage,
    dice::Dice,
    hero::{Explorer, Hurt, forward, turn},
    kit::{Figure, Kit, figure},
    look::{Burst, Fly},
    maze::{Cell, FAR},
    sound::Hear,
    tomb::{Brazier, Tomb},
};
use bevy::prelude::*;

#[derive(Clone, Copy, PartialEq, Debug)]
pub enum Kind {
    Cobra,
    Scarab,
    King,
}
impl Kind {
    fn model(self) -> &'static str {
        ["cobra", "scarab", "cobra_king"][self as usize]
    }
    pub fn wide(self) -> f32 {
        [0.35, 0.25, 0.8][self as usize]
    }
    pub fn dies(self) -> &'static str {
        "squash"
    }
    fn life(self) -> i32 {
        [2, 1, 8][self as usize]
    }
    /// Roaming, hunting: metres in a second.
    fn speed(self) -> [f32; 2] {
        [[0.8, 1.7], [1.2, 3.1], [0.0, 1.7]][self as usize]
    }
    fn moves(self) -> (&'static str, f32) {
        [("slither", 1.2), ("walk", 2.2), ("slither", 2.4)][self as usize]
    }
    fn strikes(self) -> &'static str {
        ["strike", "leap", "strike"][self as usize]
    }
    /// From where it strikes, and how far that goes.
    fn reach(self) -> [f32; 2] {
        [[1.75, 1.95], [1.5, 0.75], [3.0, 3.6]][self as usize]
    }
    /// Warning, blow, and rest afterwards in seconds. The warning can be read, and dodged.
    fn times(self) -> [f32; 3] {
        [[0.75, 0.45, 1.3], [0.5, 0.5, 0.9], [0.95, 0.5, 2.0]][self as usize]
    }
}
#[derive(Clone, Copy, PartialEq, Debug)]
enum Mind {
    Roam,
    Hunt,
    Warn(f32),
    Strike(f32, bool),
    Rest(f32),
    Stun(f32),
    Shy(f32),
    Dead(f32),
}
#[derive(Component)]
pub struct Beast {
    pub kind: Kind,
    pub at: Vec2,
    pub life: i32,
    yaw: f32,
    mind: Mind,
    start: Vec2,
    goal: Option<Cell>,
    push: Vec2,
    /// Where the leap goes.
    aim: Vec2,
}
impl Beast {
    /// False: it glanced off. The King's hood is hard while it rears up and strikes; it is open to blows as it rests.
    pub fn struck(&mut self, from: Vec2, figure: &mut Figure) -> bool {
        if self.kind == Kind::King && matches!(self.mind, Mind::Warn(_) | Mind::Strike(..)) {
            return false;
        }
        self.life -= 1;
        self.push = (self.at - from).normalize_or(Vec2::Y) * if self.kind == Kind::King { 1.0 } else { 4.5 };
        if self.life <= 0 {
            self.mind = Mind::Dead(0.0);
            figure.end_in("death");
        } else {
            // The King does not lose its head over a blow, or one could hit it until it falls.
            if self.kind != Kind::King {
                self.mind = Mind::Stun(0.7);
            }
            figure.act("hit");
        }
        true
    }
    /// Back to where it was at first, when the player has fallen. The King keeps its wounds: nobody has to start over with it.
    pub fn home(&mut self) {
        if self.life > 0 {
            (self.at, self.mind, self.goal) = (self.start, Mind::Roam, None);
            if self.kind != Kind::King {
                self.life = self.kind.life();
            }
        }
    }
    pub fn angry(&self) -> bool {
        matches!(self.mind, Mind::Hunt | Mind::Warn(_) | Mind::Strike(..) | Mind::Rest(_))
    }
    pub fn warns(&self) -> bool {
        matches!(self.mind, Mind::Warn(_) | Mind::Strike(_, false))
    }
}

pub fn spawn(commands: &mut Commands, kit: &Kit, kind: Kind, at: Vec2, yaw: f32) {
    let place = Transform::from_xyz(at.x, 0.0, at.y).with_rotation(Quat::from_rotation_y(yaw));
    let base = if kind == Kind::King { "sleep" } else { "idle" };
    let f = Figure::new(kind.model(), base).at_random((at.x * 0.37 + at.y * 0.71).fract());
    commands.spawn((
        Here,
        Beast { kind, at, life: kind.life(), yaw, mind: Mind::Roam, start: at, goal: None, push: Vec2::ZERO, aim: at },
        figure(kit, kind.model(), base, place),
    )).insert(f);
}

pub struct BeastPlugin;
impl Plugin for BeastPlugin {
    fn build(&self, app: &mut App) {
        app.add_systems(Update, think.run_if(in_state(Stage::Maze)).run_if(crate::running));
    }
}

fn think(
    mut commands: Commands,
    time: Res<Time>,
    hero: Single<&Explorer>,
    mut tomb: ResMut<Tomb>,
    fires: Query<&Brazier>,
    mut all: Query<(Entity, &mut Beast, &mut Transform, &mut Figure)>,
    mut hurt: MessageWriter<Hurt>,
    mut hear: MessageWriter<Hear>,
    mut fly: MessageWriter<Fly>,
    mut say: ResMut<Say>,
    mut dice: Local<Option<Dice>>,
    altar: Res<crate::altar::Use>,
) {
    let dice = dice.get_or_insert_with(|| Dice::new(4242));
    let dt = time.delta_secs().min(0.05);
    let far = tomb.maze.distances(Cell::of(hero.at));
    let steps = |c: Cell| if tomb.maze.inside(c) { far[tomb.index(c)] } else { FAR };
    // They do not lie on top of each other.
    let others: Vec<(Entity, Vec2, f32)> = all.iter().filter(|b| b.1.life > 0).map(|b| (b.0, b.1.at, b.1.kind.wide())).collect();
    let mut king_fell = false;
    for (e, mut b, mut at, mut f) in &mut all {
        let b = &mut *b;
        let to = hero.at - b.at;
        let gap = to.length();
        let here = Cell::of(b.at);
        let alive = hero.dead == 0.0 && !altar.0;
        // Far away nobody needs to think.
        if steps(here) > 14 && b.kind != Kind::King {
            continue;
        }
        let sees = alive && gap < 11.0 && tomb.maze.sees(b.at, hero.at);
        let fire = fires.iter().filter(|f| f.lit && f.at.distance(b.at) < 3.4 && tomb.maze.sees(f.at, b.at)).map(|f| f.at).next();
        let [mut warn, strike, rest] = b.kind.times();
        if b.kind == Kind::King && b.life <= 3 {
            warn = 0.72;
        }
        let [from, reach] = b.kind.reach();
        let mut wish = Vec2::ZERO;
        let mut face = None;
        let (clip, pace) = b.kind.moves();
        // To the next cell on the way there, then by its middle.
        let toward = |b: &Beast, c: Cell| {
            let go = if c == here { c.middle() } else { c.middle().lerp(here.middle(), 0.1) };
            (go - b.at).normalize_or_zero()
        };
        match b.mind {
            Mind::Dead(t) => {
                b.mind = Mind::Dead(t + dt);
                if t == 0.0 && b.kind == Kind::King {
                    king_fell = true;
                }
                // Sinks into the sand when nobody misses it any more.
                if t > 3.0 {
                    at.translation.y = -(t - 3.0) * 0.35;
                }
                if t > 6.0 {
                    commands.entity(e).despawn();
                    continue;
                }
            }
            Mind::Stun(t) => b.mind = if t > dt { Mind::Stun(t - dt) } else { Mind::Hunt },
            Mind::Rest(t) => {
                b.mind = if t > dt { Mind::Rest(t - dt) } else { Mind::Hunt };
                face = Some(to);
                if b.kind == Kind::Scarab {
                    wish = -to.normalize_or_zero() * 1.0;
                }
            }
            Mind::Warn(t) => {
                face = Some(to);
                if t + dt < warn {
                    b.mind = Mind::Warn(t + dt);
                } else {
                    b.mind = Mind::Strike(0.0, false);
                    b.aim = to.normalize_or(Vec2::Y);
                    f.act(b.kind.strikes());
                    hear.write(Hear::at("bite", if b.kind == Kind::Scarab { 0.4 } else { 0.8 }, b.at));
                }
            }
            Mind::Strike(t, done) => {
                let hits = if b.kind == Kind::Scarab { 0.2 } else { 0.12 };
                if b.kind == Kind::Scarab {
                    wish = b.aim * 5.0 * if t < 0.32 { 1.0 } else { 0.1 };
                    at.translation.y = (t / 0.34).min(1.0).mul_add(std::f32::consts::PI, 0.0).sin().max(0.0) * 0.55;
                }
                if !done && t >= hits && alive && gap < reach && (gap < 0.6 || to.normalize().dot(b.aim) > 0.72) {
                    hurt.write(Hurt(b.at));
                    b.mind = Mind::Strike(t + dt, true);
                } else {
                    // A leaping scarab can hit all the way; a cobra only as it lunges.
                    let over = done || b.kind != Kind::Scarab && t >= hits + 0.08;
                    b.mind = if t + dt < strike { Mind::Strike(t + dt, over) } else { Mind::Rest(rest * dice.between(0.8, 1.3)) };
                }
                if t + dt >= strike {
                    at.translation.y = 0.0;
                }
            }
            Mind::Shy(t) => {
                b.mind = if t > dt { Mind::Shy(t - dt) } else { Mind::Roam };
                if let Some(fire) = fire {
                    let away = tomb.maze.ways(here).map(|w| w.1).max_by_key(|c| (c.middle().distance(fire) * 10.0) as i32);
                    wish = away.map_or(Vec2::ZERO, |c| toward(b, c)) * 1.8;
                    face = Some(fire - b.at);
                }
            }
            Mind::Roam | Mind::Hunt => {
                let near = steps(here);
                let hunts = alive
                    && match b.kind {
                        // A snake goes by what it sees.
                        Kind::Cobra => (sees && gap < 7.0) || (b.mind == Mind::Hunt && near < 4),
                        // Scarabs smell the fear: farther in the dark.
                        Kind::Scarab => near <= if hero.torch > 0.25 { 5 } else { 8 },
                        Kind::King => tomb.maze.sanctum.has(Cell::of(hero.at)),
                    };
                if hunts && b.mind == Mind::Roam {
                    match b.kind {
                        Kind::King => {
                            hear.write(Hear::new("gong", 0.9));
                            say.big = "The Great Cobra".into();
                            say.big_for = 2.6;
                            say.tell("Get away when it rears up. Strike as it catches its breath!", 6.0);
                        }
                        Kind::Cobra => _ = hear.write(Hear::at("hiss", 0.35, b.at)),
                        Kind::Scarab => _ = hear.write(Hear::at("chitter", 0.5, b.at)),
                    }
                }
                b.mind = if hunts { Mind::Hunt } else { Mind::Roam };
                if b.kind == Kind::Scarab && fire.is_some() {
                    b.mind = Mind::Shy(1.2);
                } else if hunts {
                    if sees && gap < from {
                        b.mind = Mind::Warn(0.0);
                        f.act("windup");
                        hear.write(Hear::at(if b.kind == Kind::Scarab { "scuttle" } else { "hiss" }, 0.8, b.at));
                    } else if sees {
                        wish = to.normalize_or_zero();
                    } else if let Some((_, c)) = tomb.maze.ways(here).min_by_key(|w| steps(w.1)) {
                        wish = toward(b, c);
                    }
                    wish *= b.kind.speed()[1];
                    // Not into the light of the fire.
                    if b.kind == Kind::Scarab && fires.iter().any(|f| f.lit && f.at.distance(b.at + wish * 0.4) < 3.3 && tomb.maze.sees(f.at, b.at)) {
                        wish = Vec2::ZERO;
                    }
                } else if b.kind != Kind::King {
                    let there = b.goal.is_none_or(|g| g.middle().distance(b.at) < 0.3 || (g != here && !tomb.maze.ways(here).any(|w| w.1 == g)));
                    if there {
                        let ahead = forward(b.yaw);
                        let ways: Vec<Cell> = tomb.maze.ways(here).map(|w| w.1).collect();
                        // Rarely straight back.
                        let onward: Vec<Cell> = ways.iter().copied().filter(|c| (c.middle() - b.at).normalize_or_zero().dot(ahead) > -0.6).collect();
                        let from = if onward.is_empty() { &ways } else { &onward };
                        b.goal = (!from.is_empty()).then(|| from[dice.below(from.len())]);
                    }
                    if let Some(g) = b.goal {
                        wish = toward(b, g) * b.kind.speed()[0];
                    }
                } else if b.at.distance(b.start) > 0.5 {
                    wish = (b.start - b.at).normalize_or_zero() * 1.5;
                }
            }
        }
        if b.life > 0 {
            for &(o, p, wide) in &others {
                let away = b.at - p;
                if o != e && away.length() < wide + b.kind.wide() {
                    wish += away.normalize_or(Vec2::X) * 1.2;
                }
            }
        }
        let step = (wish + b.push) * dt;
        b.push *= (-6.0 * dt).exp();
        let wide = b.kind.wide().min(0.7) + 0.1;
        // Nobody walks through the player either.
        let mut next = tomb.push(b.at + step, wide);
        let body = next - hero.at;
        if b.life > 0 && body.length() < wide + 0.3 && !matches!(b.mind, Mind::Strike(..)) {
            next = tomb.push(hero.at + body.normalize_or(Vec2::X) * (wide + 0.3), wide);
        }
        let went = next.distance(b.at) / dt.max(1e-4);
        b.at = next;
        let look = face.unwrap_or(wish);
        if look.length() > 0.05 && b.life > 0 {
            let quick = if matches!(b.mind, Mind::Strike(..)) { 0.0 } else { 6.5 };
            b.yaw += turn(b.yaw, look.x.atan2(look.y)) * (dt * quick).min(1.0);
        }
        if matches!(b.mind, Mind::Shy(_)) {
            f.go("shy", 1.0);
        } else if went > 0.25 {
            f.go(clip, went / pace);
        } else if b.kind == Kind::King && b.mind == Mind::Roam {
            f.go("sleep", 1.0);
        } else {
            f.go("idle", 1.0);
        }
        at.translation = Vec3::new(b.at.x, at.translation.y, b.at.y);
        at.rotation = Quat::from_rotation_y(b.yaw);
        if b.kind == Kind::Scarab && b.angry() && dice.chance(dt * 1.6) {
            hear.write(Hear::at("scuttle", 0.35, b.at));
        }
    }
    if king_fell {
        tomb.king = false;
        fly.write(Fly(Burst::Star, Vec3::new(tomb.altar().x, 1.4, tomb.altar().y), 30, 2.4));
        hear.write(Hear::new("gong", 1.0));
        say.big = "The guardian has fallen".into();
        say.big_for = 2.6;
        say.tell(if tomb.seals >= crate::maze::SEALS { "The altar is awake" } else { "The altar still wants its three seals" }, 5.0);
    }
}

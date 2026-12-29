//! The labyrinth: cells with walls between them, what lies where, who can go and see where. Nothing here knows about pictures.
//!
//! x goes east and z goes south, as on the map. The way in is in the last row, the sanctum with the altar in the first.

use crate::dice::Dice;
use bevy::math::Vec2;
use std::collections::VecDeque;

/// From the middle of one cell to the next, and how thick and high walls are, in metres.
pub const CELL: f32 = 3.6;
pub const WALL: f32 = 0.4;
pub const HIGH: f32 = 3.4;
/// Half the side of the stone post where walls meet.
pub const POST: f32 = 0.29;
pub const PILLAR: f32 = 0.42;

#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash)]
pub struct Cell {
    pub x: i32,
    pub z: i32,
}
pub const fn cell(x: i32, z: i32) -> Cell {
    Cell { x, z }
}
impl Cell {
    pub fn middle(self) -> Vec2 {
        Vec2::new((self.x as f32 + 0.5) * CELL, (self.z as f32 + 0.5) * CELL)
    }
    pub fn of(at: Vec2) -> Self {
        cell((at.x / CELL).floor() as i32, (at.y / CELL).floor() as i32)
    }
    pub fn next(self, side: usize) -> Self {
        let (x, z) = SIDES[side];
        cell(self.x + x, self.z + z)
    }
    /// The wall on that side.
    pub fn edge(self, side: usize) -> Edge {
        match side {
            0 => Edge { x: self.x, z: self.z, across: true },
            1 => Edge { x: self.x + 1, z: self.z, across: false },
            2 => Edge { x: self.x, z: self.z + 1, across: true },
            _ => Edge { x: self.x, z: self.z, across: false },
        }
    }
}
/// North, east, south, west.
pub const SIDES: [(i32, i32); 4] = [(0, -1), (1, 0), (0, 1), (-1, 0)];

/// A place where a wall may stand: `across` runs from west to east on the north side of its cell, else north to south on the west side.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash)]
pub struct Edge {
    pub x: i32,
    pub z: i32,
    pub across: bool,
}
impl Edge {
    pub fn middle(self) -> Vec2 {
        let (x, z) = (self.x as f32 * CELL, self.z as f32 * CELL);
        if self.across { Vec2::new(x + CELL / 2.0, z) } else { Vec2::new(x, z + CELL / 2.0) }
    }
    pub fn cells(self) -> [Cell; 2] {
        let here = cell(self.x, self.z);
        [if self.across { cell(self.x, self.z - 1) } else { cell(self.x - 1, self.z) }, here]
    }
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Thing {
    Brazier,
    Seal,
    GoldScarab,
    Jar,
    Spikes,
    /// Two or three of them.
    Scarabs,
    Cobra,
    /// The great cobra before the last altar.
    King,
    Skeleton,
    Statue,
    Rubble,
    Bat,
}
#[derive(Clone, Copy, Debug)]
pub struct Placed {
    pub thing: Thing,
    pub cell: Cell,
    /// From the middle of the cell.
    pub off: Vec2,
    pub yaw: f32,
}
#[derive(Clone, Copy, Debug)]
pub struct Hall {
    pub x: i32,
    pub z: i32,
    pub w: i32,
    pub h: i32,
}
impl Hall {
    pub fn has(&self, c: Cell) -> bool {
        c.x >= self.x && c.z >= self.z && c.x < self.x + self.w && c.z < self.z + self.h
    }
    pub fn middle(&self) -> Vec2 {
        Vec2::new((self.x as f32 + self.w as f32 / 2.0) * CELL, (self.z as f32 + self.h as f32 / 2.0) * CELL)
    }
    fn cells(self) -> impl Iterator<Item = Cell> {
        (self.z..self.z + self.h).flat_map(move |z| (self.x..self.x + self.w).map(move |x| cell(x, z)))
    }
}

#[derive(Clone, Debug)]
pub struct Maze {
    pub floor: usize,
    pub w: i32,
    pub h: i32,
    across: Vec<bool>,
    along: Vec<bool>,
    pub start: Cell,
    /// The altar stands in its middle cell.
    pub sanctum: Hall,
    /// Landmarks: daylight falls into them.
    pub halls: Vec<Hall>,
    /// The way on, in the north wall of the sanctum.
    pub door: Edge,
    pub things: Vec<Placed>,
    /// Pillars in the halls, by the corner of the grid.
    pub pillars: Vec<(i32, i32)>,
    /// Something leans on these walls: they stay.
    fixed: Vec<Edge>,
}

pub const SEALS: usize = 3;
pub const GOLD: usize = 5;

impl Maze {
    pub fn new(floor: usize, seed: u64) -> Self {
        // A maze may turn out too short of dead ends for all that has to be hidden.
        (0..).find_map(|n| Self::attempt(floor, seed.wrapping_add(n * 7919))).unwrap()
    }
    fn attempt(floor: usize, seed: u64) -> Option<Self> {
        let mut dice = Dice::new(seed);
        let side = [9, 11, 13][floor.min(2)];
        let sanctum = Hall { x: 1 + dice.below(side as usize - 4) as i32, z: 0, w: 3, h: 3 };
        let start = cell(1 + dice.below(side as usize - 2) as i32, side - 1);
        let mut halls = Vec::new();
        for _ in 0..200 {
            let hall = Hall { x: dice.below(side as usize - 1) as i32, z: 2 + dice.below(side as usize - 4) as i32, w: 2, h: 2 };
            let apart = |o: &Hall| hall.x > o.x + o.w || o.x > hall.x + hall.w || hall.z > o.z + o.h || o.z > hall.z + hall.h;
            if halls.len() < floor + 2 && apart(&sanctum) && halls.iter().all(apart) && !hall.has(start) && !hall.has(start.next(0)) {
                halls.push(hall);
            }
        }
        let mut maze = Self {
            floor,
            w: side,
            h: side,
            across: vec![false; (side * (side + 1)) as usize],
            along: vec![false; (side * (side + 1)) as usize],
            start,
            sanctum,
            door: cell(sanctum.x + 1, 0).edge(0),
            halls,
            things: Vec::new(),
            pillars: Vec::new(),
            fixed: Vec::new(),
        };
        maze.carve(&mut dice);
        maze.furnish(&mut dice)?;
        Some(maze)
    }

    // ---- walls ----------------------------------------------------------------------------------------------------------

    pub fn inside(&self, c: Cell) -> bool {
        c.x >= 0 && c.z >= 0 && c.x < self.w && c.z < self.h
    }
    fn index(&self, e: Edge) -> Option<usize> {
        let (wide, deep) = if e.across { (self.w, self.h + 1) } else { (self.w + 1, self.h) };
        (e.x >= 0 && e.z >= 0 && e.x < wide && e.z < deep).then_some((e.z * wide + e.x) as usize)
    }
    pub fn open(&self, e: Edge) -> bool {
        self.index(e).is_some_and(|i| if e.across { self.across[i] } else { self.along[i] })
    }
    pub fn set(&mut self, e: Edge, open: bool) {
        if let Some(i) = self.index(e) {
            *(if e.across { &mut self.across[i] } else { &mut self.along[i] }) = open;
        }
    }
    pub fn edges(&self) -> impl Iterator<Item = Edge> + use<> {
        let (w, h) = (self.w, self.h);
        let across = (0..=h).flat_map(move |z| (0..w).map(move |x| Edge { x, z, across: true }));
        let along = (0..h).flat_map(move |z| (0..=w).map(move |x| Edge { x, z, across: false }));
        across.chain(along)
    }
    pub fn cells(&self) -> impl Iterator<Item = Cell> + use<> {
        let (w, h) = (self.w, self.h);
        (0..h).flat_map(move |z| (0..w).map(move |x| cell(x, z)))
    }
    /// A wall that is not the outside of the pyramid.
    fn inner(&self, e: Edge) -> bool {
        e.cells().iter().all(|&c| self.inside(c))
    }
    /// The cells one can step into.
    pub fn ways(&self, c: Cell) -> impl Iterator<Item = (usize, Cell)> + '_ {
        (0..4).filter(move |&s| self.open(c.edge(s))).map(move |s| (s, c.next(s))).filter(|n| self.inside(n.1))
    }
    pub fn hall_of(&self, c: Cell) -> Option<&Hall> {
        std::iter::once(&self.sanctum).chain(&self.halls).find(|h| h.has(c))
    }

    fn carve(&mut self, dice: &mut Dice) {
        let halls: Vec<Hall> = std::iter::once(self.sanctum).chain(self.halls.iter().copied()).collect();
        let mut seen = vec![false; (self.w * self.h) as usize];
        let spot = |m: &Self, c: Cell| (c.z * m.w + c.x) as usize;
        for hall in &halls {
            for c in hall.cells() {
                for side in [1, 2] {
                    if hall.has(c.next(side)) {
                        self.set(c.edge(side), true);
                    }
                }
            }
            for x in 1..hall.w {
                for z in 1..hall.h {
                    self.pillars.push((hall.x + x, hall.z + z));
                }
            }
        }
        let mut path = vec![self.start];
        let mut before = 0;
        let i = spot(self, self.start);
        seen[i] = true;
        while !path.is_empty() {
            // Mostly onward, which makes long corridors; now and then from somewhere earlier, which makes branches.
            let at = if dice.chance(0.12) { dice.below(path.len()) } else { path.len() - 1 };
            let c = path[at];
            let mut sides: Vec<usize> = (0..4).filter(|&s| self.inside(c.next(s)) && !seen[spot(self, c.next(s))]).collect();
            if sides.is_empty() {
                path.remove(at);
                continue;
            }
            dice.shuffle(&mut sides);
            // Straight on is a little likelier than a turn.
            let side = if sides.contains(&before) && dice.chance(0.45) { before } else { sides[0] };
            before = side;
            self.set(c.edge(side), true);
            let next = c.next(side);
            let hall = halls.iter().find(|h| h.has(next)).copied();
            let mut new: Vec<Cell> = hall.map_or_else(|| vec![next], |h| h.cells().collect());
            dice.shuffle(&mut new);
            for c in new {
                let i = spot(self, c);
                seen[i] = true;
                path.push(c);
            }
        }
        // Loops, so that one can get round a snake.
        let ends: Vec<Cell> = self.cells().filter(|&c| self.ways(c).count() == 1 && c != self.start).collect();
        for c in ends {
            if dice.chance(0.34) && self.ways(c).count() == 1 {
                let closed: Vec<usize> = (0..4).filter(|&s| self.inner(c.edge(s)) && !self.open(c.edge(s)) && !self.sanctum.has(c.next(s))).collect();
                if !closed.is_empty() {
                    let side = closed[dice.below(closed.len())];
                    self.set(c.edge(side), true);
                }
            }
        }
    }

    fn furnish(&mut self, dice: &mut Dice) -> Option<()> {
        let far = self.distances(self.start);
        let away = |c: Cell| far[(c.z * self.w + c.x) as usize];
        let mut free: Vec<Cell> = self.cells().filter(|&c| c != self.start && self.hall_of(c).is_none()).collect();
        dice.shuffle(&mut free);
        let mut ends: Vec<Cell> = free.iter().copied().filter(|&c| self.ways(c).count() == 1).collect();
        if ends.len() < SEALS + 2 {
            return None;
        }
        let mut things = Vec::new();
        let mut fixed = Vec::new();
        let corner = |dice: &mut Dice| {
            let (x, z) = (if dice.chance(0.5) { 1.0 } else { -1.0 }, if dice.chance(0.5) { 1.0 } else { -1.0 });
            // Close to the walls: nobody shall get caught between it and a post.
            Vec2::new(x, z) * 1.15
        };
        let mut put = |thing, cell, off, yaw| things.push(Placed { thing, cell, off, yaw });

        // Seals in dead ends, as far from each other and from the way in as can be.
        let mut hidden = vec![self.start];
        for _ in 0..SEALS {
            let maps: Vec<Vec<i32>> = hidden.iter().map(|&c| self.distances(c)).collect();
            let i = (0..ends.len()).max_by_key(|&i| maps.iter().map(|m| m[(ends[i].z * self.w + ends[i].x) as usize]).min())?;
            let c = ends.remove(i);
            if away(c) < 5 {
                return None;
            }
            put(Thing::Seal, c, Vec2::ZERO, 0.0);
            hidden.push(c);
            free.retain(|&f| f != c);
        }
        let mut used: Vec<Cell> = hidden.clone();
        // Fire: at the way in, in the sanctum, and then always where it is farthest to the next.
        put(Thing::Brazier, self.start, Vec2::new(1.15, 0.6), 0.0);
        let mut fires = vec![self.start, cell(self.sanctum.x + 1, 2)];
        for x in [0, 2] {
            put(Thing::Brazier, cell(self.sanctum.x + x, 2), Vec2::new(x as f32 - 1.0, 1.0) * 1.15, 0.0);
        }
        for _ in 0..(self.w * self.h / 16) {
            let maps: Vec<Vec<i32>> = fires.iter().map(|&c| self.distances(c)).collect();
            let near = |c: Cell| maps.iter().map(|m| m[(c.z * self.w + c.x) as usize]).min().unwrap_or(0);
            let Some(&c) = free.iter().filter(|c| !used.contains(c)).max_by_key(|&&c| near(c)) else { break };
            fires.push(c);
            used.push(c);
            put(Thing::Brazier, c, corner(dice), 0.0);
        }
        // Treasure in the other dead ends first, then anywhere far in.
        ends.retain(|c| !used.contains(c));
        free.sort_by_key(|&c| (!ends.contains(&c), -away(c) / 6));
        let mut spots: VecDeque<Cell> = free.iter().copied().filter(|c| !used.contains(c)).collect();
        for _ in 0..GOLD {
            let c = spots.pop_front()?;
            put(Thing::GoldScarab, c, Vec2::ZERO, 0.0);
            used.push(c);
        }
        let mut spots: Vec<Cell> = spots.into_iter().collect();
        dice.shuffle(&mut spots);
        let mut take = |ok: &dyn Fn(Cell) -> bool| spots.iter().position(|&c| ok(c)).map(|i| spots.remove(i));
        // The end of a dead end has something in it.
        while let Some(c) = take(&|c| self.ways(c).count() == 1) {
            let side = (0..4).find(|&s| self.open(c.edge(s)))?;
            let back = Vec2::new(SIDES[side].0 as f32, SIDES[side].1 as f32);
            match dice.below(3) {
                0 => {
                    let wall = c.edge((side + 2) % 4);
                    fixed.push(wall);
                    put(Thing::Skeleton, c, -back * (CELL - WALL) / 2.0, back.x.atan2(back.y));
                    put(Thing::Jar, c, -back * 1.0 + back.perp() * 1.0, dice.between(0.0, 6.0));
                }
                1 => (0..3).for_each(|i| put(Thing::Jar, c, -back * 0.95 + back.perp() * (i as f32 - 1.0) * 0.85, i as f32 * 2.0)),
                _ => put(Thing::Rubble, c, -back * 0.8, dice.between(0.0, 6.0)),
            }
        }
        let straight = |c: Cell| {
            let ways: Vec<usize> = self.ways(c).map(|w| w.0).collect();
            ways.len() == 2 && ways[1] - ways[0] == 2
        };
        for _ in 0..[3, 5, 7][self.floor.min(2)] {
            if let Some(c) = take(&|c| straight(c) && away(c) > 2) {
                put(Thing::Spikes, c, Vec2::ZERO, 0.0);
            }
        }
        for _ in 0..[4, 3, 6][self.floor.min(2)] {
            let c = take(&|c| away(c) > 5)?;
            put(Thing::Cobra, c, Vec2::ZERO, dice.between(0.0, 6.0));
        }
        for _ in 0..[0, 5, 5][self.floor.min(2)] {
            let c = take(&|c| away(c) > 5)?;
            put(Thing::Scarabs, c, Vec2::ZERO, dice.between(0.0, 6.0));
        }
        for _ in 0..self.w {
            if let Some(c) = take(&|_| true) {
                put(Thing::Jar, c, corner(dice), dice.between(0.0, 6.0));
            }
        }
        for _ in 0..self.w / 2 {
            if let Some(c) = take(&|c| away(c) > 1) {
                put(Thing::Bat, c, Vec2::new(dice.between(-0.6, 0.6), dice.between(-0.6, 0.6)), dice.between(0.0, 6.0));
            }
        }
        for hall in &self.halls {
            let c = cell(hall.x + dice.below(2) as i32, hall.z);
            put(Thing::Statue, c, Vec2::new(0.0, -0.85), 0.0);
            fixed.push(c.edge(0));
        }
        if self.floor == 2 {
            put(Thing::King, cell(self.sanctum.x + 1, 2), Vec2::new(0.0, 0.6), 0.0);
        }
        // A statue leans on its wall: that may not be a way through.
        let blocked = fixed.iter().any(|&e| self.open(e));
        self.things = things;
        self.fixed = fixed;
        (!blocked).then_some(())
    }

    /// The stones move: some walls sink and others rise, one of them as near as can be. Every place can still be reached afterwards.
    /// Gives the walls that changed.
    pub fn shift(&mut self, near: Cell, dice: &mut Dice) -> Vec<Edge> {
        let far = self.distances(near);
        let away = |m: &Self, e: Edge| e.cells().iter().map(|c| far[(c.z * m.w + c.x) as usize]).min().unwrap_or(99);
        let mut all: Vec<Edge> = self
            .edges()
            .filter(|&e| self.inner(e) && !self.fixed.contains(&e) && e.cells().iter().all(|&c| self.hall_of(c).is_none()))
            .collect();
        dice.shuffle(&mut all);
        let mut changed = Vec::new();
        let count = 2 + self.floor;
        for turn in 0..2 * count {
            let open = turn % 2 == 0;
            let mut fit: Vec<Edge> = all.iter().copied().filter(|&e| self.open(e) != open && !changed.contains(&e)).collect();
            // The first two where the player sees it.
            if turn < 2 {
                fit.sort_by_key(|&e| away(self, e));
            }
            for e in fit {
                if open && away(self, e) == 0 && turn >= 2 {
                    continue;
                }
                self.set(e, open);
                if open || self.whole() {
                    changed.push(e);
                    break;
                }
                self.set(e, !open);
            }
        }
        changed
    }
    /// Everything can be reached.
    pub fn whole(&self) -> bool {
        self.distances(self.start).iter().all(|&d| d < FAR)
    }

    // ---- ways and sight -------------------------------------------------------------------------------------------------

    /// Steps from there to every cell, by rows.
    pub fn distances(&self, from: Cell) -> Vec<i32> {
        let mut far = vec![FAR; (self.w * self.h) as usize];
        if !self.inside(from) {
            return far;
        }
        far[(from.z * self.w + from.x) as usize] = 0;
        let mut next = VecDeque::from([from]);
        while let Some(c) = next.pop_front() {
            let d = far[(c.z * self.w + c.x) as usize] + 1;
            for (_, n) in self.ways(c) {
                let there = &mut far[(n.z * self.w + n.x) as usize];
                if *there > d {
                    *there = d;
                    next.push_back(n);
                }
            }
        }
        far
    }
    /// The cells to go through, with the goal and without the start.
    pub fn path(&self, from: Cell, to: Cell) -> Vec<Cell> {
        let far = self.distances(to);
        let at = |c: Cell| if self.inside(c) { far[(c.z * self.w + c.x) as usize] } else { FAR };
        let mut path = Vec::new();
        let mut c = from;
        while at(c) > 0 && at(c) < FAR {
            let Some((_, n)) = self.ways(c).min_by_key(|w| at(w.1)) else { break };
            path.push(n);
            c = n;
        }
        path
    }
    /// No wall between two points.
    pub fn sees(&self, a: Vec2, b: Vec2) -> bool {
        let steps = (a.distance(b) / 0.25).ceil().max(1.0);
        let mut c = Cell::of(a);
        for i in 1..=steps as i32 {
            let n = Cell::of(a.lerp(b, i as f32 / steps));
            if n == c {
                continue;
            }
            let step = |c: Cell, n: Cell| {
                let side = SIDES.iter().position(|&(x, z)| (n.x - c.x, n.z - c.z) == (x, z));
                side.is_some_and(|s| self.open(c.edge(s)))
            };
            let (p, q) = (cell(n.x, c.z), cell(c.x, n.z));
            let straight = n.x == c.x || n.z == c.z;
            if !(straight && step(c, n) || !straight && (step(c, p) && step(p, n) || step(c, q) && step(q, n))) {
                return false;
            }
            c = n;
        }
        true
    }
    /// Somebody round, so wide, may stand at the place this gives.
    pub fn push(&self, mut at: Vec2, wide: f32) -> Vec2 {
        for _ in 0..2 {
            let c = Cell::of(at);
            for x in c.x..=c.x + 1 {
                for z in c.z..=c.z + 1 {
                    let post = Vec2::new(x as f32, z as f32) * CELL;
                    if self.pillars.contains(&(x, z)) {
                        let away = at - post;
                        if away.length() < PILLAR + wide {
                            at = post + away.normalize_or(Vec2::X) * (PILLAR + wide);
                        }
                    } else {
                        at = out_of(at, wide, post, Vec2::splat(POST));
                    }
                }
            }
            for side in 0..4 {
                let e = c.edge(side);
                if !self.open(e) {
                    let half = if e.across { Vec2::new(CELL / 2.0, WALL / 2.0) } else { Vec2::new(WALL / 2.0, CELL / 2.0) };
                    at = out_of(at, wide, e.middle(), half);
                }
            }
        }
        at
    }
}
pub const FAR: i32 = 9999;

/// Out of a box by the shortest way.
pub fn out_of(at: Vec2, wide: f32, middle: Vec2, half: Vec2) -> Vec2 {
    let to = at - middle;
    let near = to.clamp(-half, half);
    let gap = to - near;
    if gap == Vec2::ZERO {
        let deep = half - to.abs();
        return if deep.x < deep.y {
            Vec2::new(middle.x + (half.x + wide).copysign(to.x), at.y)
        } else {
            Vec2::new(at.x, middle.y + (half.y + wide).copysign(to.y))
        };
    }
    if gap.length() < wide { middle + near + gap.normalize() * wide } else { at }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn count(m: &Maze, t: Thing) -> usize {
        m.things.iter().filter(|p| p.thing == t).count()
    }
    #[test]
    fn one_can_walk_out_through_the_open_door() {
        for seed in 0..30 {
            let mut m = Maze::new(seed as usize % 3, seed);
            let door = m.door.middle();
            let go = |m: &Maze| {
                let mut at = door + Vec2::Y * 1.5;
                for _ in 0..60 {
                    at = m.push(at - Vec2::Y * 0.05, 0.42);
                }
                at.y
            };
            assert!(go(&m) > 0.3, "closed");
            m.set(m.door, true);
            assert!(go(&m) < -1.0, "open: {}", go(&m));
            assert!(m.whole());
            m.distances(Cell::of(door - Vec2::Y));
        }
    }
    #[test]
    fn every_maze_can_be_finished_also_after_the_stones_have_moved() {
        for seed in 0..120 {
            let floor = seed as usize % 3;
            let mut m = Maze::new(floor, seed);
            let mut dice = Dice::new(seed);
            assert!(m.whole());
            assert_eq!((count(&m, Thing::Seal), count(&m, Thing::GoldScarab)), (SEALS, GOLD));
            assert!(!m.open(m.door));
            let seals: Vec<Cell> = m.things.iter().filter(|p| p.thing == Thing::Seal).map(|p| p.cell).collect();
            let mut at = m.start;
            for s in seals {
                assert_eq!(m.path(at, s).last(), Some(&s));
                at = s;
                let changed = m.shift(at, &mut dice);
                assert!(changed.len() >= 3, "floor {floor} seed {seed}: {}", changed.len());
                assert!(m.whole());
            }
            assert!(!m.path(at, cell(m.sanctum.x + 1, 1)).is_empty());
        }
    }
    #[test]
    fn it_is_a_labyrinth() {
        for seed in 0..60 {
            let m = Maze::new(seed as usize % 3, seed);
            let ends = m.cells().filter(|&c| m.ways(c).count() == 1).count();
            assert!(ends >= 5, "{ends}");
            let far = m.distances(m.start);
            assert!(*far.iter().max().unwrap() > m.w, "short ways only");
        }
    }
    #[test]
    fn nobody_stands_in_a_wall() {
        let m = Maze::new(1, 5);
        let mut dice = Dice::new(3);
        for _ in 0..4000 {
            let c = cell(dice.below(11) as i32, dice.below(11) as i32);
            let at = c.middle() + Vec2::new(dice.between(-1.8, 1.8), dice.between(-1.8, 1.8));
            let to = m.push(at, 0.35);
            assert!(to.distance(at) < 0.9, "{at} {to}");
            for side in 0..4 {
                let e = Cell::of(to).edge(side);
                let gap = if e.across { (to.y - e.middle().y).abs() } else { (to.x - e.middle().x).abs() };
                assert!(m.open(e) || gap > WALL / 2.0 + 0.34, "{at} {to} {gap}");
            }
        }
    }
    #[test]
    fn walls_hide_what_is_behind_them() {
        let m = Maze::new(0, 2);
        for c in m.cells() {
            for side in 0..4 {
                let n = c.next(side);
                if m.inside(n) {
                    assert_eq!(m.sees(c.middle(), n.middle()), m.open(c.edge(side)));
                }
            }
        }
    }
}

//! The relic altar: a board of 6 x 6 stones. Three alike in a row are taken; four leave a sun stone, which clears its row and its
//! column when it is taken. Nothing here knows about pictures.

use crate::dice::Dice;

pub const N: usize = 6;
pub const KINDS: usize = 6;
/// Ankh, eye, lotus, sun, scarab, feather; [`SUN_STONE`] goes with every kind.
pub type Stone = u8;
pub const SUN_STONE: Stone = KINDS as Stone;
pub type At = (usize, usize);

/// What one round of falling did.
#[derive(Clone, Debug, Default)]
pub struct Round {
    pub taken: Vec<(At, Stone)>,
    /// A sun stone was made here.
    pub made: Vec<At>,
    /// Sun stones that went off.
    pub blazed: Vec<At>,
    /// From where to where in the same column; a start above the board is negative.
    pub fell: Vec<(usize, i32, usize, Stone)>,
}

#[derive(Clone, Debug)]
pub struct Board {
    pub stones: [[Stone; N]; N],
    dice: Dice,
}

impl Board {
    /// Without rows of three, and with at least one move.
    pub fn new(seed: u64) -> Self {
        let mut board = Self { stones: [[0; N]; N], dice: Dice::new(seed) };
        board.fill();
        board
    }
    fn fill(&mut self) {
        loop {
            for y in 0..N {
                for x in 0..N {
                    loop {
                        let s = self.dice.below(KINDS) as Stone;
                        self.stones[y][x] = s;
                        let row = x >= 2 && self.stones[y][x - 1] == s && self.stones[y][x - 2] == s;
                        let column = y >= 2 && self.stones[y - 1][x] == s && self.stones[y - 2][x] == s;
                        if !row && !column {
                            break;
                        }
                    }
                }
            }
            if self.a_move().is_some() {
                return;
            }
        }
    }
    pub fn at(&self, (x, y): At) -> Stone {
        self.stones[y][x]
    }
    /// Every run of three or more; a sun stone counts as whatever stands beside it.
    fn runs(&self) -> Vec<Vec<At>> {
        let mut found = Vec::new();
        for turned in [false, true] {
            for a in 0..N {
                let place = |b: usize| if turned { (a, b) } else { (b, a) };
                let mut from = 0;
                while from < N {
                    let mut kind = None;
                    let mut to = from;
                    while to < N {
                        let s = self.at(place(to));
                        if s != SUN_STONE {
                            if kind.is_some_and(|k| k != s) {
                                break;
                            }
                            kind = Some(s);
                        }
                        to += 1;
                    }
                    if to - from >= 3 {
                        found.push((from..to).map(place).collect());
                    }
                    // Sun stones at the end of this run may also begin the next.
                    let mut next = to;
                    while next > from + 1 && self.at(place(next - 1)) == SUN_STONE {
                        next -= 1;
                    }
                    from = if to == N { N } else { next.max(from + 1) };
                }
            }
        }
        found
    }
    pub fn neighbours(a: At, b: At) -> bool {
        a.0.abs_diff(b.0) + a.1.abs_diff(b.1) == 1
    }
    fn exchange(&mut self, a: At, b: At) {
        let (sa, sb) = (self.at(a), self.at(b));
        self.stones[a.1][a.0] = sb;
        self.stones[b.1][b.0] = sa;
    }
    /// Swaps two neighbours. If nothing comes of it they stay as they were.
    pub fn swap(&mut self, a: At, b: At) -> bool {
        if !Self::neighbours(a, b) {
            return false;
        }
        self.exchange(a, b);
        if self.runs().is_empty() {
            self.exchange(a, b);
            return false;
        }
        true
    }
    /// Takes what stands in rows and lets the rest fall. `None`: all is quiet. `last` is where the player's hand was.
    pub fn round(&mut self, last: Option<[At; 2]>) -> Option<Round> {
        let runs = self.runs();
        if runs.is_empty() {
            return None;
        }
        let mut gone = [[false; N]; N];
        let mut round = Round::default();
        for run in &runs {
            for &(x, y) in run {
                gone[y][x] = true;
            }
            if run.len() >= 4 {
                let hand = last.and_then(|l| l.into_iter().find(|p| run.contains(p)));
                let at = hand.unwrap_or(run[run.len() / 2]);
                if self.at(at) != SUN_STONE && !round.made.contains(&at) {
                    round.made.push(at);
                }
            }
        }
        // Sun stones set each other off.
        loop {
            let next = (0..N * N)
                .map(|i| (i % N, i / N))
                .find(|&(x, y)| gone[y][x] && self.stones[y][x] == SUN_STONE && !round.blazed.contains(&(x, y)));
            let Some((x, y)) = next else { break };
            round.blazed.push((x, y));
            for i in 0..N {
                gone[y][i] = true;
                gone[i][x] = true;
            }
        }
        for y in 0..N {
            for x in 0..N {
                if gone[y][x] {
                    round.taken.push(((x, y), self.stones[y][x]));
                }
            }
        }
        for &(x, y) in &round.made {
            gone[y][x] = false;
            self.stones[y][x] = SUN_STONE;
        }
        for x in 0..N {
            let mut to = N;
            for y in (0..N).rev() {
                if !gone[y][x] {
                    to -= 1;
                    if to != y {
                        self.stones[to][x] = self.stones[y][x];
                        round.fell.push((x, y as i32, to, self.stones[to][x]));
                    }
                }
            }
            let new = to;
            for y in (0..new).rev() {
                let s = self.dice.below(KINDS) as Stone;
                self.stones[y][x] = s;
                round.fell.push((x, y as i32 - new as i32, y, s));
            }
        }
        Some(round)
    }
    /// Some move that does something, for the hint and to know that there is one.
    pub fn a_move(&self) -> Option<(At, At)> {
        let mut trial = self.clone();
        for y in 0..N {
            for x in 0..N {
                for b in [(x + 1, y), (x, y + 1)] {
                    if b.0 < N && b.1 < N && trial.swap((x, y), b) {
                        return Some(((x, y), b));
                    }
                }
            }
        }
        None
    }
    /// New stones when nothing goes any more. True if that was so.
    pub fn stuck(&mut self) -> bool {
        if self.a_move().is_some() {
            return false;
        }
        self.fill();
        true
    }
}

/// What an altar wants: so many of each kind. The rest of the stones is worth nothing to it.
#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub struct Wish(pub [u8; KINDS]);
impl Wish {
    /// Entry, scarab maze, royal tomb.
    pub fn of(floor: usize) -> Self {
        Self([[6, 0, 0, 6, 0, 0], [0, 7, 0, 0, 9, 0], [9, 0, 7, 0, 0, 9]][floor.min(2)])
    }
    pub fn take(&mut self, s: Stone) {
        if let Some(n) = self.0.get_mut(usize::from(s)) {
            *n = n.saturating_sub(1);
        }
    }
    pub fn done(&self) -> bool {
        self.0.iter().all(|&n| n == 0)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn sound(board: &Board) {
        assert!(board.runs().is_empty());
        assert!(board.stones.iter().flatten().all(|&s| s <= SUN_STONE));
    }
    #[test]
    fn a_new_board_is_quiet_and_has_a_move() {
        for seed in 0..200 {
            let board = Board::new(seed);
            sound(&board);
            assert!(board.a_move().is_some());
        }
    }
    #[test]
    fn every_altar_can_be_filled() {
        for seed in 0..60 {
            let mut board = Board::new(seed);
            let mut wish = Wish::of(seed as usize % 3);
            let mut moves = 0;
            while !wish.done() {
                board.stuck();
                let (a, b) = board.a_move().unwrap();
                assert!(board.swap(a, b));
                let mut rounds = 0;
                while let Some(round) = board.round(Some([a, b])) {
                    assert!(round.taken.len() >= 3);
                    round.taken.iter().for_each(|t| wish.take(t.1));
                    rounds += 1;
                    assert!(rounds < 200);
                }
                sound(&board);
                moves += 1;
                assert!(moves < 400, "seed {seed}");
            }
        }
    }
    #[test]
    fn four_leave_a_sun_stone_that_clears_a_cross() {
        let mut board = Board::new(1);
        // No two neighbours alike, then a row of four.
        for y in 0..N {
            for x in 0..N {
                board.stones[y][x] = ((x + 2 * y) % 5) as Stone;
            }
        }
        board.stones[5][..4].fill(5);
        let round = board.round(None).unwrap();
        assert_eq!(round.made.len(), 1);
        assert_eq!(board.at(round.made[0]), SUN_STONE);
        let mut board = Board::new(1);
        for y in 0..N {
            for x in 0..N {
                board.stones[y][x] = ((x + 2 * y) % 5) as Stone;
            }
        }
        board.stones[3][..3].copy_from_slice(&[5, SUN_STONE, 5]);
        let round = board.round(None).unwrap();
        assert_eq!(round.blazed, [(1, 3)]);
        assert!(round.taken.len() >= 2 * N - 1);
    }
    #[test]
    fn a_swap_that_does_nothing_is_taken_back() {
        let mut board = Board::new(7);
        let before = board.stones;
        for y in 0..N {
            for x in 0..N - 1 {
                if !board.swap((x, y), (x + 1, y)) {
                    assert_eq!(board.stones, before);
                } else {
                    board.stones = before;
                }
            }
        }
        assert!(!board.swap((0, 0), (2, 0)));
    }
}

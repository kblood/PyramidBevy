//! Meshes made in code: stone faces with colour, tangents and texture laid out in metres.

use bevy::{asset::RenderAssetUsages, mesh::Indices, prelude::*, render::render_resource::PrimitiveTopology};

#[derive(Default, Clone)]
pub struct Shape {
    at: Vec<[f32; 3]>,
    out: Vec<[f32; 3]>,
    uv: Vec<[f32; 2]>,
    along: Vec<[f32; 4]>,
    ink: Vec<[f32; 4]>,
    corners: Vec<u32>,
}
/// Colour by place and by the direction the face looks.
pub type Ink<'a> = &'a dyn Fn(Vec3, Vec3) -> [f32; 4];

impl Shape {
    /// A face from its lower left corner, as seen from outside, in `nx` by `ny` pieces. `uv` is the texture at that corner and how much
    /// of it a metre is.
    pub fn face(&mut self, from: Vec3, right: Vec3, up: Vec3, (nx, ny): (u32, u32), (uv, each): (Vec2, Vec2), ink: Ink) {
        let normal = right.cross(up).normalize();
        let (wide, high) = (right.length(), up.length());
        let t = right / wide;
        let first = self.at.len() as u32;
        for j in 0..=ny {
            for i in 0..=nx {
                let (a, b) = (i as f32 / nx as f32, j as f32 / ny as f32);
                let p = from + right * a + up * b;
                self.at.push(p.into());
                self.out.push(normal.into());
                self.uv.push([uv.x + a * wide * each.x, uv.y - b * high * each.y]);
                self.along.push([t.x, t.y, t.z, 1.0]);
                self.ink.push(ink(p, normal));
            }
        }
        for j in 0..ny {
            for i in 0..nx {
                let a = first + j * (nx + 1) + i;
                let b = a + nx + 1;
                self.corners.extend([a, a + 1, b + 1, a, b + 1, b]);
            }
        }
    }
    /// A block with broken edges, the texture laid on by the place in the world.
    pub fn block(&mut self, low: Vec3, high: Vec3, cut: f32, each: f32, ink: Ink) {
        let c = cut.min((high - low).min_element() / 2.2);
        let tex = |from: Vec3, right: Vec3| {
            let across = if right.x.abs() > right.z.abs() { from.x * right.x.signum() } else { from.z * right.z.signum() };
            (Vec2::new(across * each, -from.y * each), Vec2::splat(each))
        };
        let middle = (low + high) / 2.0;
        let half = (high - low) / 2.0;
        // Out, right and up of the six faces.
        let sides = [
            (Vec3::Z, Vec3::X, Vec3::Y),
            (Vec3::X, Vec3::NEG_Z, Vec3::Y),
            (Vec3::NEG_Z, Vec3::NEG_X, Vec3::Y),
            (Vec3::NEG_X, Vec3::Z, Vec3::Y),
            (Vec3::Y, Vec3::X, Vec3::NEG_Z),
            (Vec3::NEG_Y, Vec3::X, Vec3::Z),
        ];
        let size = |d: Vec3| (d.abs() * half).element_sum();
        for (n, r, u) in sides {
            let (w, h) = (size(r) - c, size(u) - c);
            let from = middle + n * size(n) - r * w - u * h;
            let (uv, scale) = tex(from, r);
            let uv = if n.y != 0.0 { Vec2::new(from.x, from.z) * each } else { uv };
            let pieces = |s: f32| ((s * 2.0 / 0.7).ceil() as u32).clamp(1, 6);
            self.face(from, r * w * 2.0, u * h * 2.0, (pieces(w), pieces(h)), (uv, scale), ink);
        }
        if c <= 0.0 {
            return;
        }
        // The broken edges between them.
        for (n, r, u) in sides {
            for (m, along) in [(r, u), (u, r)] {
                let turned = m.cross(n);
                if !once(n, m) {
                    continue;
                }
                let l = size(along) - c;
                let dir = turned.normalize();
                let a = middle + n * size(n) + m * (size(m) - c) - dir * l;
                let up = m * c - n * c;
                let (right, up, a) = if (dir * l).cross(up).dot(n + m) > 0.0 { (dir * l * 2.0, up, a) } else { (-dir * l * 2.0, up, a + dir * l * 2.0) };
                let (uv, scale) = tex(a, right);
                self.face(a, right, up, (1, 1), (uv, scale), ink);
                // The same edge on the other side of the block.
                let a = middle + n * size(n) - m * (size(m) - c) - dir * l;
                let up = -m * c - n * c;
                let (right, up, a) = if (dir * l).cross(up).dot(n - m) > 0.0 { (dir * l * 2.0, up, a) } else { (-dir * l * 2.0, up, a + dir * l * 2.0) };
                self.face(a, right, up, (1, 1), (uv, scale), ink);
            }
        }
        for i in 0..8 {
            let s = Vec3::new(if i & 1 == 0 { -1.0 } else { 1.0 }, if i & 2 == 0 { -1.0 } else { 1.0 }, if i & 4 == 0 { -1.0 } else { 1.0 });
            let p = middle + s * half;
            let n = s.normalize();
            let mut three = [p - Vec3::new(0.0, s.y * c, s.z * c), p - Vec3::new(s.x * c, 0.0, s.z * c), p - Vec3::new(s.x * c, s.y * c, 0.0)];
            if (three[1] - three[0]).cross(three[2] - three[0]).dot(n) < 0.0 {
                three.swap(1, 2);
            }
            let first = self.at.len() as u32;
            for p in three {
                self.at.push(p.into());
                self.out.push(n.into());
                self.uv.push([p.x * each, -p.y * each]);
                self.along.push([1.0, 0.0, 0.0, 1.0]);
                self.ink.push(ink(p, n));
            }
            self.corners.extend([first, first + 1, first + 2]);
        }
    }
    /// A sheet by height, smooth: `height(x, z)` in metres.
    pub fn land(&mut self, from: Vec2, to: Vec2, n: (u32, u32), each: f32, height: &dyn Fn(f32, f32) -> f32, ink: Ink) {
        let first = self.at.len() as u32;
        for j in 0..=n.1 {
            for i in 0..=n.0 {
                let p = from + (to - from) * Vec2::new(i as f32 / n.0 as f32, j as f32 / n.1 as f32);
                let e = 0.4;
                let (dx, dz) = (height(p.x + e, p.y) - height(p.x - e, p.y), height(p.x, p.y + e) - height(p.x, p.y - e));
                let normal = Vec3::new(-dx, 2.0 * e, -dz).normalize();
                let along = Vec3::new(2.0 * e, dx, 0.0).normalize();
                let at = Vec3::new(p.x, height(p.x, p.y), p.y);
                self.at.push(at.into());
                self.out.push(normal.into());
                self.uv.push([p.x * each, p.y * each]);
                self.along.push([along.x, along.y, along.z, 1.0]);
                self.ink.push(ink(at, normal));
            }
        }
        for j in 0..n.1 {
            for i in 0..n.0 {
                let a = first + j * (n.0 + 1) + i;
                let b = a + n.0 + 1;
                self.corners.extend([a, b, b + 1, a, b + 1, a + 1]);
            }
        }
    }
    pub fn mesh(self) -> Mesh {
        Mesh::new(PrimitiveTopology::TriangleList, RenderAssetUsages::RENDER_WORLD | RenderAssetUsages::MAIN_WORLD)
            .with_inserted_attribute(Mesh::ATTRIBUTE_POSITION, self.at)
            .with_inserted_attribute(Mesh::ATTRIBUTE_NORMAL, self.out)
            .with_inserted_attribute(Mesh::ATTRIBUTE_UV_0, self.uv)
            .with_inserted_attribute(Mesh::ATTRIBUTE_TANGENT, self.along)
            .with_inserted_attribute(Mesh::ATTRIBUTE_COLOR, self.ink)
            .with_inserted_indices(Indices::U32(self.corners))
    }
}
/// Whether this pair of faces makes the edge between them; the other way round it would come twice.
fn once(n: Vec3, m: Vec3) -> bool {
    let axis = |v: Vec3| if v.x != 0.0 { 0 } else if v.y != 0.0 { 1 } else { 2 };
    matches!((axis(n), axis(m)), (2, 0) | (2, 1) | (0, 1))
}

/// Soft noise, 0 to 1, about one hill in a unit.
pub fn noise(p: Vec3) -> f32 {
    let i = p.floor();
    let f = p - i;
    let f = f * f * (3.0 - 2.0 * f);
    let at = |x: f32, y: f32, z: f32| {
        let q = i + Vec3::new(x, y, z);
        let mut h = (q.x as i32).wrapping_mul(374_761_393) ^ (q.y as i32).wrapping_mul(668_265_263) ^ (q.z as i32).wrapping_mul(1_274_126_177);
        h = (h ^ (h >> 13)).wrapping_mul(1_103_515_245);
        ((h ^ (h >> 16)) & 0xffff) as f32 / 65535.0
    };
    let x = |y: f32, z: f32| at(0.0, y, z) + (at(1.0, y, z) - at(0.0, y, z)) * f.x;
    let y = |z: f32| x(0.0, z) + (x(1.0, z) - x(0.0, z)) * f.y;
    y(0.0) + (y(1.0) - y(0.0)) * f.z
}

#[cfg(test)]
mod tests {
    use super::*;
    use bevy::mesh::VertexAttributeValues;

    #[test]
    fn a_block_is_closed_and_looks_outward() {
        let mut s = Shape::default();
        s.block(Vec3::new(-1.0, 0.0, -0.5), Vec3::new(1.0, 1.5, 0.5), 0.1, 0.3, &|_, _| [1.0; 4]);
        let (mut volume, mut area) = (0.0, Vec3::ZERO);
        for t in s.corners.chunks(3) {
            let [a, b, c] = [0, 1, 2].map(|i| Vec3::from(s.at[t[i] as usize]));
            let n = (b - a).cross(c - a);
            assert!(n.dot(Vec3::from(s.out[t[0] as usize])) > 0.0);
            volume += a.dot(b.cross(c)) / 6.0;
            area += n;
        }
        assert!(area.length() < 1e-4, "a hole: {area}");
        assert!((2.6..3.0).contains(&volume), "{volume}");
        assert!(matches!(s.mesh().attribute(Mesh::ATTRIBUTE_TANGENT), Some(VertexAttributeValues::Float32x4(_))));
    }
}

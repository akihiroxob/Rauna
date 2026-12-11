use crate::ui::Point;

#[derive(Clone, Copy, Default)]
pub enum Mode {
    #[default]
    Lower,
    Upper,
    Digits,
    Symbols,
}

impl Mode {
    pub fn from_tab(tab: i32) -> Self {
        [Self::Lower, Self::Upper, Self::Digits, Self::Symbols][tab as usize]
    }

    pub fn tab(self) -> usize {
        self as usize
    }

    pub fn keys(self) -> [&'static str; 9] {
        match self {
            Self::Lower => [
                "abc", "def", "ghi", "jkl", "mno", "pqrs", "tuv", "wxyz", " ",
            ],
            Self::Upper => [
                "ABC", "DEF", "GHI", "JKL", "MNO", "PQRS", "TUV", "WXYZ", " ",
            ],
            Self::Digits => ["1", "2", "3", "4", "5", "6", "7", "8", "90"],
            Self::Symbols => [
                "!\"#$", "%&'(", ")*+,", "-./:", ";<=>", "?@[\\", "]^_`", "{|}~", " ",
            ],
        }
    }
}

pub fn key_at(point: Point) -> Option<usize> {
    let x = point.x - 92;
    let y = point.y - 200;
    if !(0..282).contains(&x) || !(0..162).contains(&y) {
        return None;
    }
    Some((y / 54 * 3 + x / 94) as usize)
}

pub fn character(mode: Mode, start: Point, end: Point) -> Option<char> {
    let index = key_at(start)?;
    let dx = i64::from(end.x) - i64::from(start.x);
    let dy = i64::from(end.y) - i64::from(start.y);
    let direction = if dx.abs().max(dy.abs()) < 14 {
        0
    } else if dx.abs() >= dy.abs() {
        if dx < 0 { 1 } else { 3 }
    } else if dy < 0 {
        2
    } else {
        4
    };
    mode.keys()[index].chars().nth(direction)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn every_printable_ascii_character_is_reachable() {
        let mut found = Vec::new();
        for tab in 0..4 {
            for index in 0..9 {
                let start = Point {
                    x: 135 + index % 3 * 94,
                    y: 226 + index / 3 * 54,
                };
                for (x, y) in [(0, 0), (-20, 0), (0, -20), (20, 0), (0, 20)] {
                    if let Some(c) = character(
                        Mode::from_tab(tab),
                        start,
                        Point {
                            x: start.x + x,
                            y: start.y + y,
                        },
                    ) {
                        found.push(c as u8);
                    }
                }
            }
        }
        assert!((32..=126).all(|byte| found.contains(&byte)));
    }
}

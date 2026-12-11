pub const DISPLAY_SIZE: i32 = 466;
const EDGE_WIDTH: i32 = 56;
const EDGE_HALF_SPAN: i32 = 104;
const SWIPE_DISTANCE: u32 = 80;
const TAP_RADIUS_SQUARED: i32 = 12 * 12;

#[derive(Clone, Copy, Debug, Default, Eq, PartialEq)]
pub enum Screen {
    #[default]
    Main,
    Clock,
    Settings,
    Messages,
    Setting(Setting),
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum Setting {
    Wifi,
    Brightness,
    Volume,
    DeviceInfo,
}

#[derive(Clone, Copy)]
pub struct Point {
    pub x: i32,
    pub y: i32,
}

impl Point {
    pub fn inside_display(self) -> bool {
        if !(0..DISPLAY_SIZE).contains(&self.x) || !(0..DISPLAY_SIZE).contains(&self.y) {
            return false;
        }
        let x = 2 * self.x + 1 - DISPLAY_SIZE;
        let y = 2 * self.y + 1 - DISPLAY_SIZE;
        x * x + y * y <= DISPLAY_SIZE * DISPLAY_SIZE
    }
}

pub enum PointerEvent {
    Down(Point),
    Move(Point),
    Up(Point),
    Cancel,
}

#[derive(Default)]
pub struct Navigation {
    screen: Screen,
    gesture: Option<Gesture>,
}

struct Gesture {
    start: Point,
    may_be_tap: bool,
}

impl Gesture {
    fn moved_to(&mut self, point: Point) {
        if !point.inside_display() {
            self.may_be_tap = false;
            return;
        }
        let dx = point.x - self.start.x;
        let dy = point.y - self.start.y;
        self.may_be_tap &= dx * dx + dy * dy <= TAP_RADIUS_SQUARED;
    }
}

impl Navigation {
    pub fn screen(&self) -> Screen {
        self.screen
    }

    pub fn handle(&mut self, event: PointerEvent) {
        match event {
            PointerEvent::Down(start) => {
                self.gesture = start.inside_display().then_some(Gesture {
                    start,
                    may_be_tap: true,
                });
            }
            PointerEvent::Move(point) => {
                if let Some(gesture) = self.gesture.as_mut() {
                    gesture.moved_to(point);
                }
            }
            PointerEvent::Up(end) => {
                if let Some(mut gesture) = self.gesture.take() {
                    if !end.inside_display() {
                        return;
                    }
                    gesture.moved_to(end);
                    let next = swipe(self.screen, gesture.start, end).or_else(|| {
                        gesture
                            .may_be_tap
                            .then(|| tap(self.screen, gesture.start, end))
                            .flatten()
                    });
                    if let Some(next) = next {
                        self.screen = next;
                    }
                }
            }
            PointerEvent::Cancel => self.gesture = None,
        }
    }
}

#[derive(Clone, Copy, Eq, PartialEq)]
enum Direction {
    Down,
    Up,
    Right,
    Left,
}

fn swipe(screen: Screen, start: Point, end: Point) -> Option<Screen> {
    use Direction::*;
    use Screen::*;

    let dx = end.x - start.x;
    let dy = end.y - start.y;
    let horizontal = dx.unsigned_abs();
    let vertical = dy.unsigned_abs();
    let near_x_center = (start.x - DISPLAY_SIZE / 2).abs() <= EDGE_HALF_SPAN;
    let near_y_center = (start.y - DISPLAY_SIZE / 2).abs() <= EDGE_HALF_SPAN;
    let far_edge = DISPLAY_SIZE - EDGE_WIDTH;

    let direction = if vertical >= SWIPE_DISTANCE && vertical * 2 >= horizontal * 3 && near_x_center
    {
        if dy > 0 && start.y < EDGE_WIDTH {
            Down
        } else if dy < 0 && start.y >= far_edge {
            Up
        } else {
            return None;
        }
    } else if horizontal >= SWIPE_DISTANCE && horizontal * 2 >= vertical * 3 && near_y_center {
        if dx > 0 && start.x < EDGE_WIDTH {
            Right
        } else if dx < 0 && start.x >= far_edge {
            Left
        } else {
            return None;
        }
    } else {
        return None;
    };

    match (screen, direction) {
        (Main, Down) => Some(Clock),
        (Main, Up) => Some(Settings),
        (Main, Right) => Some(Messages),
        (Clock, Up) | (Settings, Down) | (Messages, Left) => Some(Main),
        _ => None,
    }
}

fn tap(screen: Screen, start: Point, end: Point) -> Option<Screen> {
    match screen {
        Screen::Settings => {
            let setting = setting_at(start)?;
            (setting_at(end) == Some(setting)).then_some(Screen::Setting(setting))
        }
        Screen::Setting(_)
            if [start, end]
                .iter()
                .all(|point| (8..66).contains(&point.x) && (193..273).contains(&point.y)) =>
        {
            Some(Screen::Settings)
        }
        _ => None,
    }
}

fn setting_at(point: Point) -> Option<Setting> {
    if !(98..368).contains(&point.x) {
        return None;
    }
    match point.y {
        130..171 => Some(Setting::Wifi),
        183..224 => Some(Setting::Brightness),
        236..277 => Some(Setting::Volume),
        289..330 => Some(Setting::DeviceInfo),
        _ => None,
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn gesture(nav: &mut Navigation, start: (i32, i32), end: (i32, i32)) {
        nav.handle(PointerEvent::Down(Point {
            x: start.0,
            y: start.1,
        }));
        nav.handle(PointerEvent::Up(Point { x: end.0, y: end.1 }));
    }

    #[test]
    fn opens_and_closes_each_root_from_its_edge() {
        let mut nav = Navigation::default();
        for (screen, first_edge, reverse_edge) in [
            (Screen::Clock, (233, 20), (233, 445)),
            (Screen::Settings, (233, 445), (233, 20)),
            (Screen::Messages, (20, 233), (445, 233)),
        ] {
            gesture(&mut nav, first_edge, (233, 233));
            assert_eq!(nav.screen(), screen);
            gesture(&mut nav, reverse_edge, (233, 233));
            assert_eq!(nav.screen(), Screen::Main);
        }
    }

    #[test]
    fn ignores_right_edge_center_short_diagonal_and_outside_gestures() {
        let mut nav = Navigation::default();
        for (start, end) in [
            ((445, 233), (233, 233)),
            ((180, 180), (180, 300)),
            ((233, 20), (233, 90)),
            ((233, 20), (345, 140)),
            ((0, 0), (233, 233)),
            ((233, 20), (233, 500)),
        ] {
            gesture(&mut nav, start, end);
            assert_eq!(nav.screen(), Screen::Main);
        }
        nav.handle(PointerEvent::Down(Point { x: 233, y: 20 }));
        nav.handle(PointerEvent::Cancel);
        nav.handle(PointerEvent::Up(Point { x: 233, y: 200 }));
        assert_eq!(nav.screen(), Screen::Main);
    }

    #[test]
    fn opens_settings_details_and_uses_the_back_hit_area() {
        let mut nav = Navigation::default();
        gesture(&mut nav, (233, 445), (233, 233));

        nav.handle(PointerEvent::Down(Point { x: 233, y: 152 }));
        nav.handle(PointerEvent::Move(Point { x: 233, y: 205 }));
        nav.handle(PointerEvent::Up(Point { x: 233, y: 152 }));
        assert_eq!(nav.screen(), Screen::Settings);

        for (y, setting) in [
            (150, Setting::Wifi),
            (203, Setting::Brightness),
            (256, Setting::Volume),
            (309, Setting::DeviceInfo),
        ] {
            gesture(&mut nav, (233, y), (234, y));
            assert_eq!(nav.screen(), Screen::Setting(setting));
            gesture(&mut nav, (233, 20), (233, 233));
            assert_eq!(nav.screen(), Screen::Setting(setting));
            gesture(&mut nav, (26, 233), (26, 233));
            assert_eq!(nav.screen(), Screen::Settings);
        }
    }
}

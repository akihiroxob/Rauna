use std::time::{Duration, SystemTime, UNIX_EPOCH};

use minifb::{Key, KeyRepeat, Window};
use rauna_app::room::{self, Occupancy, RoomState};
use rauna_renderer::{AlignedAsset, HEIGHT, Renderer, WIDTH};

use crate::{rgb565_to_rgb888, within_display};

const COLOR_KEY: u16 = 0xf81f;
static MILNA_SLEEP: AlignedAsset<{ include_bytes!("../../assets/room/MilnaSleep.a3d").len() }> =
    AlignedAsset(*include_bytes!("../../assets/room/MilnaSleep.a3d"));

// Monday, 2026-12-14 JST. These timestamps are confined to the Mac preview.
const SCENARIOS: [(Key, u64, &str); 3] = [
    (Key::F1, 1_797_230_400, "15:40"),
    (Key::F2, 1_797_217_200, "12:00"),
    (Key::F3, 1_797_253_200, "22:00"),
];

pub struct Preview {
    day: Vec<u32>,
    night: Vec<u32>,
    model_pixels: Vec<u16>,
    awake: Renderer,
    asleep: Renderer,
    fixed_time: Option<SystemTime>,
    lid_closed: bool,
}

impl Preview {
    pub fn new() -> Result<Self, &'static str> {
        let image = room::preview_background()?;
        let day: Vec<_> = image
            .as_chunks::<2>()
            .0
            .iter()
            .enumerate()
            .map(|(index, &value)| {
                if within_display(index % WIDTH, index / WIDTH) {
                    rgb565_to_rgb888(u16::from_le_bytes(value))
                } else {
                    0
                }
            })
            .collect();
        let night = day.iter().map(|&pixel| night_color(pixel)).collect();
        let mut awake = Renderer::milna_home()?;
        awake.set_background(COLOR_KEY);
        let mut asleep = Renderer::new(&MILNA_SLEEP.0)?;
        asleep.set_background(COLOR_KEY);
        Ok(Self {
            day,
            night,
            model_pixels: vec![COLOR_KEY; WIDTH * HEIGHT],
            awake,
            asleep,
            fixed_time: None,
            lid_closed: false,
        })
    }

    pub fn update(&mut self, window: &mut Window) -> SystemTime {
        for (key, timestamp, time) in SCENARIOS {
            if window.is_key_pressed(key, KeyRepeat::No) {
                self.fixed_time = Some(UNIX_EPOCH + Duration::from_secs(timestamp));
                window.set_title(&format!("Rauna Simulator · {time} JST"));
            }
        }
        if window.is_key_pressed(Key::F4, KeyRepeat::No) {
            self.fixed_time = None;
            window.set_title("Rauna Simulator");
        }
        if window.is_key_pressed(Key::L, KeyRepeat::No) {
            self.lid_closed = !self.lid_closed;
        }
        self.fixed_time.unwrap_or_else(SystemTime::now)
    }

    pub fn lid_closed(&self) -> bool {
        self.lid_closed
    }

    pub fn draw(
        &mut self,
        time: SystemTime,
        pixels: &mut [u32],
        dt_ms: f32,
    ) -> Result<(), &'static str> {
        let state = RoomState::at(time);
        pixels.copy_from_slice(if state.night { &self.night } else { &self.day });
        let (model, left, top, size) = match state.occupancy {
            Occupancy::Present => (&mut self.awake, 135, 198, 234),
            Occupancy::Sleeping => (&mut self.asleep, 28, 186, 156),
            Occupancy::Empty => return Ok(()),
        };
        model.render(dt_ms, |y, rows, tile| {
            self.model_pixels[y * WIDTH..(y + rows) * WIDTH].copy_from_slice(tile);
        })?;
        for y in 0..size {
            let source_row = y * HEIGHT / size * WIDTH;
            for x in 0..size {
                let source = self.model_pixels[source_row + x * WIDTH / size];
                if source != COLOR_KEY && within_display(left + x, top + y) {
                    let color = rgb565_to_rgb888(source);
                    pixels[(top + y) * WIDTH + left + x] = if state.night {
                        night_color(color)
                    } else {
                        color
                    };
                }
            }
        }
        Ok(())
    }
}

fn night_color(color: u32) -> u32 {
    let r = (color >> 16) * 45 / 100;
    let g = ((color >> 8) & 255) * 51 / 100;
    let b = (color & 255) * 68 / 100;
    (r << 16) | (g << 8) | b
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn room_clears_the_model_when_milna_leaves() {
        let mut preview = Preview::new().unwrap();
        let mut frame = vec![0; WIDTH * HEIGHT];
        let time = |index: usize| UNIX_EPOCH + Duration::from_secs(SCENARIOS[index].1);

        preview.draw(time(1), &mut frame, 0.0).unwrap();
        let empty = frame.clone();
        preview.draw(time(0), &mut frame, 0.0).unwrap();
        assert_ne!(frame, empty);
        preview.draw(time(2), &mut frame, 0.0).unwrap();
        let asleep = frame.clone();
        preview.draw(time(2), &mut frame, 1000.0).unwrap();
        assert_ne!(frame, asleep);
        preview.draw(time(2), &mut frame, 2000.0).unwrap();
        assert_eq!(frame, asleep);
        preview.draw(time(1), &mut frame, 0.0).unwrap();
        assert_eq!(frame, empty);
    }
}

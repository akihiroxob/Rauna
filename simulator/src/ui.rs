use minifb::{MouseButton, MouseMode, Window};
use miniz_oxide::inflate::decompress_to_vec_zlib_with_limit;
use rauna_app::ui::{Navigation, Point, PointerEvent, Screen, Setting};
use rauna_renderer::{HEIGHT, WIDTH};

use crate::rgb565_to_rgb888;

#[derive(Default)]
pub struct MouseInput {
    was_pressed: bool,
}

impl MouseInput {
    pub fn update(&mut self, window: &Window, nav: &mut Navigation) {
        let pressed = window.get_mouse_down(MouseButton::Left);
        let previous = std::mem::replace(&mut self.was_pressed, pressed);
        let point = window.get_mouse_pos(MouseMode::Pass).map(|(x, y)| Point {
            x: x.floor() as i32,
            y: y.floor() as i32,
        });
        match (previous, pressed, point) {
            (false, true, Some(point)) => nav.handle(PointerEvent::Down(point)),
            (true, true, Some(point)) => nav.handle(PointerEvent::Move(point)),
            (true, false, Some(point)) => nav.handle(PointerEvent::Up(point)),
            (_, _, None) => nav.handle(PointerEvent::Cancel),
            (false, false, _) => {}
        }
    }
}

pub fn draw_preview(screen: Screen, pixels: &mut [u32]) -> Result<(), &'static str> {
    let source = match screen {
        Screen::Main => return Err("The main screen requires the 3D renderer"),
        Screen::Clock => include_bytes!("../assets/ui/clock.rgb565.zlib").as_slice(),
        Screen::Settings => include_bytes!("../assets/ui/settings.rgb565.zlib").as_slice(),
        Screen::Messages => include_bytes!("../assets/ui/messages.rgb565.zlib").as_slice(),
        Screen::Setting(Setting::Wifi) => {
            include_bytes!("../assets/ui/wifi_off.rgb565.zlib").as_slice()
        }
        Screen::Setting(Setting::Brightness) => {
            include_bytes!("../assets/ui/brightness.rgb565.zlib").as_slice()
        }
        Screen::Setting(Setting::Volume) => {
            include_bytes!("../assets/ui/volume.rgb565.zlib").as_slice()
        }
        Screen::Setting(Setting::DeviceInfo) => {
            include_bytes!("../assets/ui/device_info.rgb565.zlib").as_slice()
        }
    };

    let rgb565 = decompress_to_vec_zlib_with_limit(source, WIDTH * HEIGHT * 2)
        .map_err(|_| "Failed to decode UI preview")?;
    if rgb565.len() != WIDTH * HEIGHT * 2 || pixels.len() != WIDTH * HEIGHT {
        return Err("Invalid UI preview dimensions");
    }
    for (pixel, &bytes) in pixels.iter_mut().zip(rgb565.as_chunks::<2>().0) {
        *pixel = rgb565_to_rgb888(u16::from_le_bytes(bytes));
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn all_previews_fill_the_circular_display() {
        let mut pixels = vec![0; WIDTH * HEIGHT];
        for screen in [
            Screen::Clock,
            Screen::Settings,
            Screen::Messages,
            Screen::Setting(Setting::Wifi),
            Screen::Setting(Setting::Brightness),
            Screen::Setting(Setting::Volume),
            Screen::Setting(Setting::DeviceInfo),
        ] {
            pixels.fill(u32::MAX);
            draw_preview(screen, &mut pixels).unwrap();
            assert!(!pixels.contains(&u32::MAX));
            assert_ne!(pixels[HEIGHT / 2 * WIDTH + WIDTH / 2], 0);
            for (i, &pixel) in pixels.iter().enumerate() {
                if !crate::within_display(i % WIDTH, i / WIDTH) {
                    assert_eq!(pixel, 0);
                }
            }
        }
    }
}

use miniz_oxide::inflate::decompress_to_vec_zlib_with_limit;

use crate::levels::{Level, Levels, STEP};
use crate::ui::{DISPLAY_SIZE, Screen, Setting};
use crate::wifi::{Scan, Wifi};

const ROW_BYTES: usize = DISPLAY_SIZE as usize * 2;
const FRAME_BYTES: usize = ROW_BYTES * DISPLAY_SIZE as usize;
const SLIDER_X: usize = 76;
const SLIDER_ROW_BYTES: usize = 314 * 2;
pub const SLIDER_ROWS: std::ops::Range<usize> = 120..312;

/// Decodes a screen into full-screen little-endian RGB565 pixels.
pub fn decode(screen: Screen, levels: Levels, wifi: &Wifi) -> Result<Vec<u8>, &'static str> {
    let source = match screen {
        Screen::Main => return Err("The main screen requires the 3D renderer"),
        Screen::Clock => include_bytes!("../../../assets/ui/clock.rgb565.zlib").as_slice(),
        Screen::Settings => include_bytes!("../../../assets/ui/settings.rgb565.zlib").as_slice(),
        Screen::Messages => include_bytes!("../../../assets/ui/messages.rgb565.zlib").as_slice(),
        Screen::Setting(Setting::Wifi) if wifi.enabled() => {
            include_bytes!("../../../assets/ui/wifi_on.rgb565.zlib").as_slice()
        }
        Screen::Setting(Setting::Wifi) => {
            include_bytes!("../../../assets/ui/wifi_off.rgb565.zlib").as_slice()
        }
        Screen::WifiNetworks => match wifi.scan() {
            Scan::Searching(_) => {
                include_bytes!("../../../assets/ui/networks_searching.rgb565.zlib").as_slice()
            }
            Scan::Failed => {
                include_bytes!("../../../assets/ui/networks_failed.rgb565.zlib").as_slice()
            }
            Scan::Found(names) if !names.is_empty() => {
                include_bytes!("../../../assets/ui/networks.rgb565.zlib").as_slice()
            }
            _ => include_bytes!("../../../assets/ui/networks_empty.rgb565.zlib").as_slice(),
        },
        Screen::Setting(Setting::Brightness) => {
            include_bytes!("../../../assets/ui/brightness.rgb565.zlib").as_slice()
        }
        Screen::Setting(Setting::Volume) => {
            include_bytes!("../../../assets/ui/volume.rgb565.zlib").as_slice()
        }
        Screen::Setting(Setting::DeviceInfo) => {
            include_bytes!("../../../assets/ui/device_info.rgb565.zlib").as_slice()
        }
    };

    let mut rgb565 = decompress_to_vec_zlib_with_limit(source, FRAME_BYTES)
        .map_err(|_| "Failed to decode UI preview")?;
    if rgb565.len() != FRAME_BYTES {
        return Err("Invalid UI preview dimensions");
    }
    if let Some(level) = screen.level() {
        update_level(&mut rgb565, level, levels)?;
    }
    if screen == Screen::WifiNetworks {
        let (page, total, names) = wifi.page();
        for (index, name) in names.iter().enumerate() {
            let mut display: String = name.chars().take(22).collect();
            if name.chars().count() > 22 {
                display.truncate(
                    display
                        .char_indices()
                        .nth(19)
                        .map_or(display.len(), |(i, _)| i),
                );
                display.push_str("...");
            }
            draw_network_text(&mut rgb565, 101, 128 + index * 48, &display);
        }
        if total > 1 {
            draw_network_text(&mut rgb565, 215, 319, &format!("{}/{total}", page + 1));
        }
    }
    Ok(rgb565)
}

fn draw_network_text(frame: &mut [u8], start_x: usize, start_y: usize, text: &str) {
    const GLYPHS: &[u8; 95 * 12 * 22] = include_bytes!("../../../assets/ui/ssid-glyphs.bin");
    for (column, character) in text.chars().enumerate() {
        let code = if (' '..='~').contains(&character) {
            character as usize
        } else {
            b'?' as usize
        };
        let glyph = (code - b' ' as usize) * 12 * 22;
        for (row, pixels) in GLYPHS[glyph..glyph + 12 * 22]
            .as_chunks::<12>()
            .0
            .iter()
            .enumerate()
        {
            for (x, &opacity) in pixels.iter().enumerate() {
                let opacity = u16::from(opacity);
                if opacity == 0 {
                    continue;
                }
                let at = ((start_y + row) * DISPLAY_SIZE as usize + start_x + column * 12 + x) * 2;
                let bg = u16::from_le_bytes([frame[at], frame[at + 1]]);
                let blend = |back, ink| (back * (31 - opacity) + ink * opacity + 15) / 31;
                let r = blend(bg >> 11, 29);
                let g = blend((bg >> 5) & 63, 55);
                let b = blend(bg & 31, 23);
                frame[at..at + 2].copy_from_slice(&((r << 11) | (g << 5) | b).to_le_bytes());
            }
        }
    }
}

/// Updates only the icon, percentage and slider area in an existing frame.
pub fn update_level(frame: &mut [u8], level: Level, levels: Levels) -> Result<(), &'static str> {
    if frame.len() != FRAME_BYTES {
        return Err("Invalid UI preview dimensions");
    }
    let atlas = match level {
        Level::Brightness => include_bytes!("../../../assets/ui/brightness-levels.bin").as_slice(),
        Level::Volume => include_bytes!("../../../assets/ui/volume-levels.bin").as_slice(),
    };
    let index = usize::from((levels.get(level) - level.minimum()) / STEP);
    let count = usize::from((100 - level.minimum()) / STEP) + 1;
    let header_size = (count + 1) * 4;
    let header = atlas
        .get(..header_size)
        .ok_or("Invalid slider atlas header")?;
    let (offsets, _) = header.as_chunks::<4>();
    let start = u32::from_le_bytes(offsets[index]) as usize;
    let end = u32::from_le_bytes(offsets[index + 1]) as usize;
    let crop = atlas[header_size..]
        .get(start..end)
        .ok_or("Invalid slider atlas position")?;
    let size = SLIDER_ROW_BYTES * SLIDER_ROWS.len();
    let pixels = decompress_to_vec_zlib_with_limit(crop, size)
        .map_err(|_| "Failed to decode slider preview")?;
    if pixels.len() != size {
        return Err("Invalid slider preview dimensions");
    }
    for (y, row) in SLIDER_ROWS.zip(pixels.as_chunks::<SLIDER_ROW_BYTES>().0) {
        let x = y * ROW_BYTES + SLIDER_X * 2;
        frame[x..x + SLIDER_ROW_BYTES].copy_from_slice(row);
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn wifi_results_render_names_and_track_the_current_page() {
        let mut wifi = Wifi::default();
        wifi.begin_scan();
        let request = wifi.request().unwrap();
        let busy = decode(Screen::WifiNetworks, Levels::default(), &wifi).unwrap();
        assert!(
            wifi.complete(
                request,
                Ok(["ABC", "DEF", "GHI", "JKL", "MNO"]
                    .map(str::to_owned)
                    .to_vec())
            )
        );
        let first = decode(Screen::WifiNetworks, Levels::default(), &wifi).unwrap();
        assert_ne!(busy, first);
        wifi.scroll(true);
        let second = decode(Screen::WifiNetworks, Levels::default(), &wifi).unwrap();
        assert_ne!(first, second);
        assert_ne!(
            second,
            decode(Screen::WifiNetworks, Levels::default(), &Wifi::default()).unwrap()
        );
    }

    #[test]
    fn every_slider_level_changes_the_rendered_frame() {
        for (setting, level) in [
            (Setting::Brightness, Level::Brightness),
            (Setting::Volume, Level::Volume),
        ] {
            let mut frame = decode(
                Screen::Setting(setting),
                Levels::default(),
                &Wifi::default(),
            )
            .unwrap();
            let mut previous = None;
            for value in (level.minimum()..=100).step_by(usize::from(STEP)) {
                let levels = Levels::from_bytes([value, value]);
                update_level(&mut frame, level, levels).unwrap();
                assert_ne!(previous.as_ref(), Some(&frame));
                previous = Some(frame.clone());
            }
        }
    }
}

use miniz_oxide::inflate::decompress_to_vec_zlib_with_limit;

use crate::levels::{Level, Levels, STEP};
use crate::ui::{DISPLAY_SIZE, Screen, Setting};

const ROW_BYTES: usize = DISPLAY_SIZE as usize * 2;
const FRAME_BYTES: usize = ROW_BYTES * DISPLAY_SIZE as usize;
const SLIDER_X: usize = 88;
const SLIDER_ROW_BYTES: usize = 290 * 2;
pub const SLIDER_ROWS: std::ops::Range<usize> = 120..306;

/// Decodes a screen into full-screen little-endian RGB565 pixels.
pub fn decode(screen: Screen, levels: Levels) -> Result<Vec<u8>, &'static str> {
    let source = match screen {
        Screen::Main => return Err("The main screen requires the 3D renderer"),
        Screen::Clock => include_bytes!("../../../assets/ui/clock.rgb565.zlib").as_slice(),
        Screen::Settings => include_bytes!("../../../assets/ui/settings.rgb565.zlib").as_slice(),
        Screen::Messages => include_bytes!("../../../assets/ui/messages.rgb565.zlib").as_slice(),
        Screen::Setting(Setting::Wifi) => {
            include_bytes!("../../../assets/ui/wifi_off.rgb565.zlib").as_slice()
        }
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
    Ok(rgb565)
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
    fn every_slider_level_changes_the_rendered_frame() {
        for (setting, level) in [
            (Setting::Brightness, Level::Brightness),
            (Setting::Volume, Level::Volume),
        ] {
            let mut frame = decode(Screen::Setting(setting), Levels::default()).unwrap();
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

use miniz_oxide::inflate::decompress_to_vec_zlib_with_limit;

use crate::ui::{DISPLAY_SIZE, Screen, Setting};

const FRAME_BYTES: usize = DISPLAY_SIZE as usize * DISPLAY_SIZE as usize * 2;

/// Decodes a static preview into full-screen little-endian RGB565 pixels.
pub fn decode(screen: Screen) -> Result<Vec<u8>, &'static str> {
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

    let rgb565 = decompress_to_vec_zlib_with_limit(source, FRAME_BYTES)
        .map_err(|_| "Failed to decode UI preview")?;
    if rgb565.len() != FRAME_BYTES {
        return Err("Invalid UI preview dimensions");
    }
    Ok(rgb565)
}

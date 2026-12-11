use rauna_app::ui::{DISPLAY_SIZE, Screen};
use rauna_renderer::{HEIGHT, TILE_ROWS, WIDTH};

unsafe extern "C" {
    fn board_display_init();
    fn board_display_draw_rows(y: i32, rows: i32, pixels: *const u16);
}

pub struct Display;

impl Display {
    pub fn new() -> Self {
        unsafe { board_display_init() };
        Self
    }

    pub fn draw_preview(&mut self, screen: Screen) -> Result<(), &'static str> {
        let data = rauna_app::preview::decode(screen)?;
        let mut tile = vec![0; WIDTH * TILE_ROWS];
        for (index, bytes) in data.chunks(WIDTH * TILE_ROWS * 2).enumerate() {
            let rows = bytes.len() / (WIDTH * 2);
            let pixels = &mut tile[..WIDTH * rows];
            for (pixel, &raw) in pixels.iter_mut().zip(bytes.as_chunks::<2>().0) {
                *pixel = u16::from_le_bytes(raw);
            }
            self.draw_rows(index * TILE_ROWS, rows, pixels);
        }
        Ok(())
    }

    pub fn draw_rows(&mut self, y: usize, rows: usize, pixels: &[u16]) {
        assert!(rows > 0 && rows <= TILE_ROWS);
        assert!(y <= HEIGHT - rows);
        assert_eq!(pixels.len(), WIDTH * rows);
        unsafe { board_display_draw_rows(y as i32, rows as i32, pixels.as_ptr()) };
    }
}

const _: () = assert!(WIDTH == DISPLAY_SIZE as usize && HEIGHT == DISPLAY_SIZE as usize);

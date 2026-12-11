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

    pub fn draw_rows(&mut self, y: usize, rows: usize, pixels: &[u16]) {
        assert!(rows > 0 && rows <= TILE_ROWS);
        assert!(y <= HEIGHT - rows);
        assert_eq!(pixels.len(), WIDTH * rows);
        unsafe { board_display_draw_rows(y as i32, rows as i32, pixels.as_ptr()) };
    }
}

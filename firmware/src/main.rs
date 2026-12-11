mod display;
mod touch;

use display::Display;
use rauna_app::ui::Screen;
use rauna_renderer::{AlignedAsset, Renderer};

use esp_idf_svc::sys::{
    MALLOC_CAP_8BIT, MALLOC_CAP_INTERNAL, MALLOC_CAP_SPIRAM, heap_caps_get_free_size,
};

use std::thread;
use std::time::{Duration, Instant};

static FOX: AlignedAsset<{ include_bytes!("../../assets/Fox.a3d").len() }> =
    AlignedAsset(*include_bytes!("../../assets/Fox.a3d"));

fn main() {
    esp_idf_svc::sys::link_patches();
    esp_idf_svc::log::EspLogger::initialize_default();

    let mut display = Display::new();
    println!("Display initialized");

    let mut renderer = Renderer::new(&FOX.0).expect("Renderer initialization failed");
    println!("Renderer initialized");
    println!("Model size: {} bytes", FOX.0.len());

    let touch = match touch::start() {
        Ok(touch) => {
            println!("Touch initialized");
            Some(touch)
        }
        Err(error) => {
            println!("Touch initialization failed: {error}");
            None
        }
    };
    let mut previous_screen = Screen::Main;

    let mut previous_time = Instant::now();
    let mut stats_time = Instant::now();
    let mut frames = 0u32;

    loop {
        let now = Instant::now();

        let dt_ms = (now - previous_time).as_secs_f32() * 1000.0;

        previous_time = now;

        let screen = touch
            .as_ref()
            .map_or(Screen::Main, |screen| *screen.lock().unwrap());
        if screen == Screen::Main {
            renderer
                .render(dt_ms, |y, rows, pixels| {
                    display.draw_rows(y, rows, pixels);
                })
                .expect("Rendering failed");

            frames += 1;
        } else if screen != previous_screen {
            display
                .draw_preview(screen)
                .expect("Drawing UI preview failed");
        }

        if screen != previous_screen {
            println!("Screen: {screen:?}");
            previous_screen = screen;
            frames = 0;
            stats_time = Instant::now();
        }

        let elapsed = stats_time.elapsed().as_secs_f32();

        if screen == Screen::Main && elapsed >= 1.0 {
            let fps = frames as f32 / elapsed;

            let internal =
                unsafe { heap_caps_get_free_size(MALLOC_CAP_INTERNAL | MALLOC_CAP_8BIT) };

            let psram = unsafe { heap_caps_get_free_size(MALLOC_CAP_SPIRAM) };

            println!(
                "FPS: {:.1} | SRAM: {} KiB | PSRAM: {} KiB",
                fps,
                internal / 1024,
                psram / 1024,
            );

            frames = 0;
            stats_time = Instant::now();
        }

        thread::sleep(Duration::from_millis(if screen == Screen::Main {
            1
        } else {
            10
        }));
    }
}

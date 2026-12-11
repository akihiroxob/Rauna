mod display;
mod settings;
mod touch;

use display::Display;
use rauna_app::levels::Level;
use rauna_app::preview;
use rauna_app::ui::{Navigation, Screen};
use rauna_renderer::{AlignedAsset, HEIGHT, Renderer};

use esp_idf_svc::sys::{
    MALLOC_CAP_8BIT, MALLOC_CAP_INTERNAL, MALLOC_CAP_SPIRAM, heap_caps_get_free_size,
};

use std::sync::{Arc, Mutex};
use std::thread;
use std::time::{Duration, Instant};

static FOX: AlignedAsset<{ include_bytes!("../../assets/Fox.a3d").len() }> =
    AlignedAsset(*include_bytes!("../../assets/Fox.a3d"));

fn main() {
    esp_idf_svc::sys::link_patches();
    esp_idf_svc::log::EspLogger::initialize_default();

    let (settings_store, initial) = match settings::open() {
        Ok((store, levels)) => (Some(store), levels),
        Err(error) => {
            println!("Settings could not be loaded: {error}");
            (None, Default::default())
        }
    };
    let mut display = Display::new();
    let mut brightness = initial.get(Level::Brightness);
    if let Err(error) = display.set_brightness(brightness) {
        println!("Brightness could not be applied: {error}");
    }
    println!(
        "Settings loaded: brightness={brightness}% volume={}%",
        initial.get(Level::Volume)
    );
    println!("Display initialized");

    let mut renderer = Renderer::new(&FOX.0).expect("Renderer initialization failed");
    println!("Renderer initialized");
    println!("Model size: {} bytes", FOX.0.len());

    let navigation = Arc::new(Mutex::new(Navigation::new(initial)));
    match touch::start(Arc::clone(&navigation)) {
        Ok(()) => println!("Touch initialized"),
        Err(error) => println!("Touch initialization failed: {error}"),
    }
    let mut previous_screen = Screen::Main;
    let mut previous_levels = initial;
    let mut previous_committed = initial;
    let mut preview_frame = Vec::new();

    let mut previous_time = Instant::now();
    let mut stats_time = Instant::now();
    let mut frames = 0u32;

    loop {
        let now = Instant::now();

        let dt_ms = (now - previous_time).as_secs_f32() * 1000.0;

        previous_time = now;

        let (screen, levels, committed) = {
            let nav = navigation.lock().unwrap();
            (nav.screen(), nav.levels(), nav.committed_levels())
        };

        let requested_brightness = levels.get(Level::Brightness);
        if brightness != requested_brightness {
            if let Err(error) = display.set_brightness(requested_brightness) {
                println!("Brightness could not be applied: {error}");
            }
            brightness = requested_brightness;
        }

        if committed != previous_committed {
            if let Some(store) = &settings_store {
                match settings::save(store, committed) {
                    Ok(()) => println!(
                        "Settings saved: brightness={}% volume={}%",
                        committed.get(Level::Brightness),
                        committed.get(Level::Volume),
                    ),
                    Err(error) => println!("Settings could not be saved: {error}"),
                }
            }
            previous_committed = committed;
        }

        if screen == Screen::Main {
            if previous_screen != Screen::Main {
                preview_frame = Vec::new();
            }
            renderer
                .render(dt_ms, |y, rows, pixels| {
                    display.draw_rows(y, rows, pixels);
                })
                .expect("Rendering failed");

            frames += 1;
        } else if screen != previous_screen {
            preview_frame = preview::decode(screen, levels).expect("Decoding preview failed");
            display.draw_preview_rows(&preview_frame, 0..HEIGHT);
        } else if let Some(level) = screen.level()
            && levels.get(level) != previous_levels.get(level)
        {
            preview::update_level(&mut preview_frame, level, levels)
                .expect("Updating slider failed");
            display.draw_preview_rows(&preview_frame, preview::SLIDER_ROWS);
        }
        previous_levels = levels;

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

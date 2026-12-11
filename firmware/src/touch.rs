use std::sync::{Arc, Mutex};
use std::thread;
use std::time::Duration;

use esp_idf_svc::hal::delay::TickType;
use esp_idf_svc::hal::gpio::PinDriver;
use esp_idf_svc::hal::i2c::{I2cConfig, I2cDriver};
use esp_idf_svc::hal::peripherals::Peripherals;
use esp_idf_svc::hal::units::Hertz;
use esp_idf_svc::sys::EspError;
use rauna_app::ui::{DISPLAY_SIZE, Navigation, Point, PointerEvent, Screen};

const TOUCH_ADDRESS: u8 = 0x15;
const TOUCH_STATUS: u8 = 0x02;

pub fn start() -> Result<Arc<Mutex<Screen>>, Box<dyn std::error::Error>> {
    let pins = Peripherals::take()?;
    let mut reset = PinDriver::output(pins.pins.gpio7)?;
    reset.set_high()?;
    thread::sleep(Duration::from_millis(200));
    reset.set_low()?;
    thread::sleep(Duration::from_millis(200));
    reset.set_high()?;
    thread::sleep(Duration::from_millis(200));

    let mut i2c = I2cDriver::new(
        pins.i2c0,
        pins.pins.gpio47,
        pins.pins.gpio48,
        &I2cConfig::new().baudrate(Hertz(300_000)),
    )?;
    read_contact(&mut i2c)?;

    let screen = Arc::new(Mutex::new(Screen::Main));
    let current = Arc::clone(&screen);
    thread::Builder::new()
        .name("rauna-touch".into())
        .stack_size(6144)
        .spawn(move || {
            let _reset = reset;
            let mut nav = Navigation::default();
            let mut last = None;
            let mut wait_for_release = false;
            loop {
                let before = nav.screen();
                match read_contact(&mut i2c) {
                    Ok(Some(point)) if !wait_for_release => {
                        let event = if last.replace(point).is_some() {
                            PointerEvent::Move(point)
                        } else {
                            PointerEvent::Down(point)
                        };
                        nav.handle(event);
                    }
                    Ok(Some(_)) => {}
                    Ok(None) => {
                        wait_for_release = false;
                        if let Some(point) = last.take() {
                            nav.handle(PointerEvent::Up(point));
                        }
                    }
                    Err(_) => {
                        wait_for_release |= last.take().is_some();
                        nav.handle(PointerEvent::Cancel);
                    }
                }
                if nav.screen() != before {
                    *current.lock().unwrap() = nav.screen();
                }
                thread::sleep(Duration::from_millis(10));
            }
        })?;
    Ok(screen)
}

fn read_contact(i2c: &mut I2cDriver<'_>) -> Result<Option<Point>, EspError> {
    let mut report = [0; 5];
    i2c.write_read(
        TOUCH_ADDRESS,
        &[TOUCH_STATUS],
        &mut report,
        TickType::new_millis(10).ticks(),
    )?;
    if report[0] & 0x0f == 0 || report[1] >> 6 == 1 {
        return Ok(None);
    }

    let x = i32::from(u16::from_be_bytes([report[1] & 0x0f, report[2]]));
    let y = i32::from(u16::from_be_bytes([report[3] & 0x0f, report[4]]));

    // Match the vendor's 0xC0 panel orientation and keep the inclusive edge in bounds.
    Ok(Some(Point {
        x: (DISPLAY_SIZE - x).min(DISPLAY_SIZE - 1),
        y: (DISPLAY_SIZE - y).min(DISPLAY_SIZE - 1),
    }))
}

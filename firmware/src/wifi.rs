use esp_idf_svc::eventloop::EspSystemEventLoop;
use esp_idf_svc::hal::modem::Modem;
use esp_idf_svc::wifi::{ClientConfiguration, Configuration, WifiDriver};
use rauna_app::ui::Navigation;
use std::sync::{Arc, Mutex};
use std::thread;
use std::time::{Duration, Instant};

pub fn start(
    modem: Modem<'static>,
    nav: Arc<Mutex<Navigation>>,
) -> Result<(), Box<dyn std::error::Error>> {
    let mut driver = WifiDriver::new(modem, EspSystemEventLoop::take()?, None)?;
    driver.set_configuration(&Configuration::Client(ClientConfiguration::default()))?;
    thread::Builder::new()
        .name("rauna-wifi".into())
        .stack_size(8192)
        .spawn(move || worker(&mut driver, &nav))?;
    Ok(())
}

fn worker(driver: &mut WifiDriver<'_>, nav: &Mutex<Navigation>) {
    let mut applied = None;
    let mut active = None::<(u32, Instant)>;

    loop {
        let (enabled, request) = {
            let state = nav.lock().unwrap();
            (state.wifi().enabled(), state.wifi().request())
        };

        if applied != Some(enabled) {
            if !enabled {
                if active.take().is_some() {
                    let _ = driver.stop_scan();
                }
                let _ = driver.stop();
            }
            applied = Some(enabled);
        }
        if enabled {
            if let Some((id, since)) = active {
                let done = driver.is_scan_done();
                if done == Ok(true) {
                    let result = driver.get_scan_result().map(|mut found| {
                        found.sort_by_key(|ap| std::cmp::Reverse(ap.signal_strength));
                        found.into_iter().map(|ap| ap.ssid.to_string()).collect()
                    });
                    complete(nav, id, result);
                    active = None;
                } else if done.is_err() || since.elapsed() >= Duration::from_secs(8) {
                    let _ = driver.stop_scan();
                    nav.lock().unwrap().wifi_mut().complete(id, Err(()));
                    active = None;
                }
            } else if let Some(id) = request {
                let result = (|| {
                    if !driver.is_started()? {
                        driver.start()?;
                    }
                    driver.start_scan(&Default::default(), false)
                })();
                match result {
                    Ok(()) => {
                        println!("Wi-Fi scan started");
                        active = Some((id, Instant::now()));
                    }
                    Err(error) => complete(nav, id, Err(error)),
                }
            }
        }
        thread::sleep(Duration::from_millis(30));
    }
}

fn complete(
    nav: &Mutex<Navigation>,
    request: u32,
    result: Result<Vec<String>, esp_idf_svc::sys::EspError>,
) {
    match &result {
        Ok(names) => println!("Wi-Fi scan finished: {} access points", names.len()),
        Err(error) => println!("Wi-Fi scan failed: {error}"),
    }
    nav.lock()
        .unwrap()
        .wifi_mut()
        .complete(request, result.map_err(|_| ()));
}

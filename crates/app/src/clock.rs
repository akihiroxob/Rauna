use std::time::{SystemTime, UNIX_EPOCH};

use chrono::{DateTime, Datelike, FixedOffset, Timelike};

use crate::preview::{centered, draw_mask};
use crate::ui::DISPLAY_SIZE;
use crate::wifi::Wifi;

const DIGIT_WIDTH: usize = 40;
const DIGIT_HEIGHT: usize = 64;
const WEEKDAY_WIDTH: usize = 64;
const WEEKDAY_HEIGHT: usize = 24;
const DIGITS: &[u8; 12 * DIGIT_WIDTH * DIGIT_HEIGHT] =
    include_bytes!("../../../assets/ui/clock-digits.bin");
const WEEKDAYS: &[u8; 7 * WEEKDAY_WIDTH * WEEKDAY_HEIGHT] =
    include_bytes!("../../../assets/ui/clock-weekdays.bin");

#[derive(Clone, Copy, PartialEq, Eq)]
pub struct Face {
    unix_minute: Option<i64>,
    wifi_status: &'static str,
}

impl Face {
    pub fn new(now: Option<SystemTime>, wifi: &Wifi) -> Self {
        Self {
            unix_minute: now
                .and_then(|now| now.duration_since(UNIX_EPOCH).ok())
                .and_then(|elapsed| i64::try_from(elapsed.as_secs()).ok())
                .map(|seconds| seconds / 60),
            wifi_status: if wifi.is_connected() {
                "Wi-Fi CONNECTED"
            } else if wifi.enabled() {
                "Wi-Fi OFFLINE"
            } else {
                "Wi-Fi OFF"
            },
        }
    }

    fn japan_time(self) -> Option<DateTime<FixedOffset>> {
        let jst = FixedOffset::east_opt(9 * 60 * 60).unwrap();
        self.unix_minute
            .and_then(|minute| DateTime::from_timestamp_secs(minute * 60))
            .map(|utc| utc.with_timezone(&jst))
    }

    pub(crate) fn draw(self, frame: &mut [u8]) {
        let local = self.japan_time();
        let time = local.map_or_else(
            || "--:--".into(),
            |date| format!("{:02}:{:02}", date.hour(), date.minute()),
        );
        let x = (DISPLAY_SIZE as usize - time.len() * DIGIT_WIDTH) / 2;
        let digit_size = DIGIT_WIDTH * DIGIT_HEIGHT;
        for (column, character) in time.bytes().enumerate() {
            let index = match character {
                b':' => 10,
                b'-' => 11,
                digit => usize::from(digit - b'0'),
            };
            draw_mask::<DIGIT_WIDTH>(
                frame,
                x + column * DIGIT_WIDTH,
                274,
                &DIGITS[index * digit_size..(index + 1) * digit_size],
            );
        }
        if let Some(date) = local {
            centered(
                frame,
                344,
                &format!(
                    "{:04} / {:02} / {:02}",
                    date.year(),
                    date.month(),
                    date.day()
                ),
            );
            let weekday = date.weekday().num_days_from_monday() as usize;
            let size = WEEKDAY_WIDTH * WEEKDAY_HEIGHT;
            draw_mask::<WEEKDAY_WIDTH>(
                frame,
                (DISPLAY_SIZE as usize - WEEKDAY_WIDTH) / 2,
                370,
                &WEEKDAYS[weekday * size..(weekday + 1) * size],
            );
        } else {
            centered(frame, 348, "WAITING FOR TIME");
        }
        centered(frame, 405, self.wifi_status);
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use chrono::{NaiveDate, Weekday};
    use std::time::Duration;

    #[test]
    fn japan_date_and_weekday_advance_at_jst_midnight() {
        let wifi = Wifi::default();
        let utc = NaiveDate::from_ymd_opt(2024, 2, 29)
            .unwrap()
            .and_hms_opt(14, 59, 0)
            .unwrap()
            .and_utc();
        let instant = UNIX_EPOCH + Duration::from_secs(utc.timestamp() as u64);
        let before = Face::new(Some(instant), &wifi);
        assert!(before == Face::new(Some(instant + Duration::from_secs(59)), &wifi));
        let after = Face::new(Some(instant + Duration::from_secs(60)), &wifi);
        assert!(before != after);
        let before = before.japan_time().unwrap();
        let after = after.japan_time().unwrap();
        assert_eq!(
            (before.hour(), before.minute(), before.weekday()),
            (23, 59, Weekday::Thu)
        );
        assert_eq!(
            (after.hour(), after.minute(), after.weekday()),
            (0, 0, Weekday::Fri)
        );
        assert_eq!((after.month(), after.day()), (3, 1));
        assert!(Face::new(None, &wifi).japan_time().is_none());
    }
}

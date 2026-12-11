use std::time::{SystemTime, UNIX_EPOCH};

use chrono::{DateTime, Datelike, FixedOffset, NaiveDate, Timelike};

use crate::preview::{centered, draw_mask, draw_text};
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
const YEAR_END_LABELS: &[u8; 2 * WEEKDAY_WIDTH * WEEKDAY_HEIGHT] =
    include_bytes!("../../../assets/ui/clock-year-end.bin");

const JAPAN_ANCHOR_YEAR: i32 = 2026;
const RAUNA_ANCHOR_YEAR: i32 = 2460;
const DAYS_PER_MONTH: u32 = 30;
const DAYS_IN_MONTHS: u32 = 12 * DAYS_PER_MONTH;
const RAUNA_WEEKDAYS: [&str; 7] = ["Hor", "Mak", "Mir", "Ser", "Tow", "Low", "Lop"];

#[derive(Debug, PartialEq, Eq)]
enum RaunaDay {
    Month { month: u32, day: u32 },
    YearEnd(u32),
    ExtraDay,
}

fn rauna_date(japan: NaiveDate) -> (i32, RaunaDay) {
    let year = RAUNA_ANCHOR_YEAR + (japan.year() - JAPAN_ANCHOR_YEAR);
    let offset = japan.ordinal0();
    let leap = u32::from(japan.leap_year());
    let day = if offset < DAYS_IN_MONTHS {
        RaunaDay::Month {
            month: offset / DAYS_PER_MONTH + 1,
            day: offset % DAYS_PER_MONTH + 1,
        }
    } else if offset == DAYS_IN_MONTHS && leap == 1 {
        RaunaDay::ExtraDay
    } else {
        RaunaDay::YearEnd(offset - DAYS_IN_MONTHS + 1 - leap)
    };
    (year, day)
}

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
            let mask = &DIGITS[index * digit_size..(index + 1) * digit_size];
            for y in [98, 274] {
                draw_mask::<DIGIT_WIDTH>(frame, x + column * DIGIT_WIDTH, y, mask);
            }
        }
        if let Some(date) = local {
            let weekday = date.weekday().num_days_from_monday() as usize;
            let (year, day) = rauna_date(date.date_naive());
            let size = WEEKDAY_WIDTH * WEEKDAY_HEIGHT;
            match day {
                RaunaDay::Month { month, day } => {
                    centered(frame, 167, &format!("{year:04} / {month:02} / {day:02}"));
                }
                RaunaDay::YearEnd(day) => {
                    draw_text(frame, 159, 167, &format!("{year:04}"));
                    draw_mask::<WEEKDAY_WIDTH>(frame, 207, 167, &YEAR_END_LABELS[..size]);
                    draw_text(frame, 271, 167, &format!("{day}"));
                }
                RaunaDay::ExtraDay => {
                    draw_text(frame, 177, 167, &format!("{year:04}"));
                    draw_mask::<WEEKDAY_WIDTH>(frame, 225, 167, &YEAR_END_LABELS[size..]);
                }
            }
            centered(frame, 193, RAUNA_WEEKDAYS[weekday]);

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

    #[test]
    fn both_years_roll_over_at_jst_new_year() {
        let wifi = Wifi::default();
        let utc = DateTime::parse_from_rfc3339("2026-12-31T14:59:59Z").unwrap();
        let instant = UNIX_EPOCH + Duration::from_secs(utc.timestamp() as u64);
        let before = Face::new(Some(instant), &wifi).japan_time().unwrap();
        let after = Face::new(Some(instant + Duration::from_secs(1)), &wifi)
            .japan_time()
            .unwrap();
        assert_eq!(
            rauna_date(before.date_naive()),
            (2460, RaunaDay::YearEnd(5))
        );
        assert_eq!(
            rauna_date(after.date_naive()),
            (2461, RaunaDay::Month { month: 1, day: 1 })
        );
        assert_eq!((after.year(), after.hour(), after.minute()), (2027, 0, 0));
        assert_eq!(before.weekday().succ(), after.weekday());
    }

    #[test]
    fn end_of_year_uses_the_japan_year_length() {
        let date = |year, day| rauna_date(NaiveDate::from_ymd_opt(year, 12, day).unwrap());
        assert_eq!(
            date(2026, 26),
            (2460, RaunaDay::Month { month: 12, day: 30 })
        );
        assert_eq!(date(2026, 27), (2460, RaunaDay::YearEnd(1)));
        assert_eq!(
            date(2028, 25),
            (2462, RaunaDay::Month { month: 12, day: 30 })
        );
        assert_eq!(date(2028, 26), (2462, RaunaDay::ExtraDay));
        assert_eq!(date(2028, 27), (2462, RaunaDay::YearEnd(1)));
        assert_eq!(date(2028, 31), (2462, RaunaDay::YearEnd(5)));
    }
}

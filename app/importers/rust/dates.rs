//! Dates des exports ADE : `AAAAMMJJThhmmssZ` lu en instant, écrit en RFC 3339 (UTC et Paris).
//!
//! La lecture est écrite ici parce que ses tolérances (espaces avant un nombre, nombres plus courts
//! que leur largeur) et ses messages d'erreur remontent jusqu'au Python : `jiff::fmt::strtime` ne
//! donne pas les mêmes.

use jiff::Timestamp;
use jiff::civil::DateTime;
use jiff::tz::{self, Offset, TimeZone};
use std::ops::RangeInclusive;

/// Les règles de Paris sont dans le binaire : celles du système ne sont pas lues.
static PARIS_TIME_ZONE: TimeZone = tz::get!("Europe/Paris");

const INVALID_MESSAGE: &str = "input contains invalid characters";
const OUT_OF_RANGE_MESSAGE: &str = "input is out of range";
const TOO_SHORT_MESSAGE: &str = "premature end of input";
const TOO_LONG_MESSAGE: &str = "trailing input";

fn digits(input: &mut &str, max_len: usize) -> Result<i64, &'static str> {
    if input.is_empty() {
        return Err(TOO_SHORT_MESSAGE);
    }
    let len = input
        .bytes()
        .take(max_len)
        .take_while(u8::is_ascii_digit)
        .count();
    if len == 0 {
        return Err(INVALID_MESSAGE);
    }
    let (number, rest) = input.split_at(len);
    *input = rest;
    number.parse().map_err(|_| OUT_OF_RANGE_MESSAGE)
}

/// Un nombre de `max_len` chiffres au plus, après des espaces éventuels.
fn field(input: &mut &str, max_len: usize, range: RangeInclusive<i8>) -> Result<i8, &'static str> {
    *input = input.trim_start();
    i8::try_from(digits(input, max_len)?)
        .ok()
        .filter(|number| range.contains(number))
        .ok_or(OUT_OF_RANGE_MESSAGE)
}

/// Quatre chiffres au plus, ou autant qu'il y en a derrière un signe.
fn year(input: &mut &str) -> Result<i32, &'static str> {
    *input = input.trim_start();
    let (sign, max_len) = if let Some(rest) = input.strip_prefix('-') {
        *input = rest;
        (-1, usize::MAX)
    } else if let Some(rest) = input.strip_prefix('+') {
        *input = rest;
        (1, usize::MAX)
    } else {
        (1, 4)
    };
    i32::try_from(sign * digits(input, max_len)?).map_err(|_| OUT_OF_RANGE_MESSAGE)
}

fn literal(input: &mut &str, expected: char) -> Result<(), &'static str> {
    if input.is_empty() {
        return Err(TOO_SHORT_MESSAGE);
    }
    *input = input.strip_prefix(expected).ok_or(INVALID_MESSAGE)?;
    Ok(())
}

/// Lit `AAAAMMJJThhmmssZ`. Une année hors de 0 à 9999 est hors limites ; la seconde 60 d'une
/// seconde intercalaire est lue comme 59 (RFC 5545, 3.3.12).
pub fn parse_utc(value: &str) -> Result<Timestamp, &'static str> {
    let input = &mut &*value;
    let year = year(input)?;
    let month = field(input, 2, 1..=12)?;
    let day = field(input, 2, 1..=31)?;
    literal(input, 'T')?;
    let hour = field(input, 2, 0..=23)?;
    let minute = field(input, 2, 0..=59)?;
    let second = field(input, 2, 0..=60)?.min(59);
    literal(input, 'Z')?;
    if !input.is_empty() {
        return Err(TOO_LONG_MESSAGE);
    }
    let year = i16::try_from(year)
        .ok()
        .filter(|year| (0..=9999).contains(year))
        .ok_or(OUT_OF_RANGE_MESSAGE)?;
    DateTime::new(year, month, day, hour, minute, second, 0)
        .and_then(|utc_time| Offset::UTC.to_timestamp(utc_time))
        .map_err(|_| OUT_OF_RANGE_MESSAGE)
}

/// `AAAA-MM-JJThh:mm:ss+hh:mm`, pour un décalage nul ou positif (UTC, Paris) arrondi à la minute.
fn rfc3339(instant: Timestamp, offset: Offset) -> String {
    let offset_minutes = (offset.seconds() + 30) / 60;
    format!(
        "{}+{:02}:{:02}",
        offset.to_datetime(instant).strftime("%Y-%m-%dT%H:%M:%S"),
        offset_minutes / 60,
        offset_minutes % 60
    )
}

pub fn rfc3339_utc(instant: Timestamp) -> String {
    rfc3339(instant, Offset::UTC)
}

pub fn rfc3339_paris(instant: Timestamp) -> String {
    rfc3339(instant, PARIS_TIME_ZONE.to_offset(instant))
}

/// La date et l'heure qu'il est à Paris à cet instant.
pub fn paris_time(instant: Timestamp) -> DateTime {
    PARIS_TIME_ZONE.to_offset(instant).to_datetime(instant)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_paris_offsets_around_transitions() {
        for (value, written) in [
            ("20260329T005959Z", "2026-03-29T01:59:59+01:00"),
            ("20260329T010000Z", "2026-03-29T03:00:00+02:00"),
            ("20261025T003000Z", "2026-10-25T02:30:00+02:00"),
            ("20261025T013000Z", "2026-10-25T02:30:00+01:00"),
            ("19000101T120000Z", "1900-01-01T12:09:21+00:09"),
            ("21010701T120000Z", "2101-07-01T14:00:00+02:00"),
        ] {
            assert_eq!(rfc3339_paris(parse_utc(value).unwrap()), written);
        }
    }

    #[test]
    fn test_leap_second_is_read_as_59() {
        let instant = parse_utc("20161231T235960Z").unwrap();
        assert_eq!(rfc3339_utc(instant), "2016-12-31T23:59:59+00:00");
    }

    #[test]
    fn test_errors() {
        for (value, message) in [
            ("20261110", TOO_SHORT_MESSAGE),
            ("+02611106100000Z", OUT_OF_RANGE_MESSAGE),
            ("20261110T100000", TOO_SHORT_MESSAGE),
            ("20261110T100000z", INVALID_MESSAGE),
            ("20261110T100000Z ", TOO_LONG_MESSAGE),
            ("20260229T100000Z", OUT_OF_RANGE_MESSAGE),
            ("-00010101T100000Z", INVALID_MESSAGE),
            ("-0001 0101T100000Z", OUT_OF_RANGE_MESSAGE),
            ("99991231T100000Z", OUT_OF_RANGE_MESSAGE),
        ] {
            assert_eq!(parse_utc(value), Err(message), "{value}");
        }
    }
}

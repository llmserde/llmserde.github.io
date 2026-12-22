//! Single-threaded browser adapter to the released llmserde crate.
//!
//! The host writes UTF-8 bytes at input(len), calls parse(flags) and copies
//! length() bytes from the returned address. Each new call to input or parse
//! invalidates the previous address. Parsing can grow WebAssembly memory.

use llmserde::{parse_with_report, CandidateSelection, ParseConfig};
use serde_json::Value;
use std::cell::RefCell;

thread_local! {
    static DATA: RefCell<Vec<u8>> = const { RefCell::new(Vec::new()) };
}

#[no_mangle]
pub extern "C" fn input(size: usize) -> *mut u8 {
    // Match the demo's editor limit before allocating. The underlying parser
    // keeps its published policy, including its own independent size limits.
    assert!(size <= 64 * 1024);
    DATA.with_borrow_mut(|bytes| {
        bytes.resize(size, 0);
        bytes.as_mut_ptr()
    })
}

#[no_mangle]
pub extern "C" fn parse(flags: u32) -> *const u8 {
    // Flags are zero for pasted replies. Reference cases can set their own
    // repair (bit 0), salvage (bit 1) and selection (bits 2 and 3) controls.
    let policy = ParseConfig::new()
        .with_error_input_capture(false)
        .with_json5_fallback(false)
        .with_repair_truncated(flags & 1 != 0)
        .with_salvage_nested(flags & 2 != 0)
        .with_candidate_selection(match flags >> 2 {
            0 => CandidateSelection::RejectAmbiguous,
            1 => CandidateSelection::First,
            2 => CandidateSelection::Last,
            _ => panic!("unsupported selection"),
        });

    DATA.with_borrow_mut(|bytes| {
        let raw = std::str::from_utf8(bytes).expect("TextEncoder produces UTF-8");
        let envelope = match parse_with_report::<Value>(raw, policy) {
            Ok(accepted) => serde_json::to_value(accepted),
            Err(rejected) => serde_json::to_value(rejected),
        }
        .expect("an acceptance or rejection envelope");
        *bytes = serde_json::to_vec_pretty(&envelope).unwrap();
        bytes.as_ptr()
    })
}

#[no_mangle]
pub extern "C" fn length() -> usize {
    DATA.with_borrow(Vec::len)
}

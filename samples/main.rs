use std::collections::HashMap;
use std::sync::{Arc, Mutex};

/// A cart that is safe to share.
#[derive(Debug, Clone, Default)]
pub struct Cart<'a> {
    items: HashMap<&'a str, u32>,
    total: Option<f64>,
}

impl<'a> Cart<'a> {
    pub fn add(&mut self, name: &'a str, qty: u32) -> Result<(), CartError> {
        if let Some(count) = self.items.get_mut(name) {
            *count += qty;
        } else {
            self.items.insert(name, qty);
        }
        Ok(())
    }
}

#[tokio::main]
async fn main() -> Result<(), Box<dyn std::error::Error>> {
    let cart = Arc::new(Mutex::new(Cart::default()));
    let mut handles = vec![];
    for name in ["chair", "lamp"].iter() {
        let cart = Arc::clone(&cart);
        handles.push(tokio::spawn(async move {
            cart.lock().unwrap().add(name, 1)?;
            Ok::<_, CartError>(())
        }));
    }
    match handles.len() {
        0 => println!("empty"),
        n if n > 1 => println!("{n} items"),
        _ => unreachable!(),
    }
    Ok(())
}

use rusqlite::{Connection, Row, params_from_iter};
use serde::Serialize;

use crate::error::AppError;

#[derive(Serialize)]
pub struct StockItem {
    pub id: i64,
    pub place: String,
    pub section: String,
    pub item: String,
    pub ingredient_id: Option<i64>,
    pub qty: Option<String>,
    pub expires: Option<String>,
    pub date_label: Option<String>,
    pub notes: Option<String>,
    pub status: String,
    pub days_left: Option<i64>,
    pub opened_at: Option<String>,
}

const COLUMNS: &str = "id, place, section, item, ingredient_id, qty, expires, date_label, notes, status, days_left, opened_at";

fn from_row(row: &Row) -> rusqlite::Result<StockItem> {
    Ok(StockItem {
        id: row.get(0)?,
        place: row.get(1)?,
        section: row.get(2)?,
        item: row.get(3)?,
        ingredient_id: row.get(4)?,
        qty: row.get(5)?,
        expires: row.get(6)?,
        date_label: row.get(7)?,
        notes: row.get(8)?,
        status: row.get(9)?,
        days_left: row.get(10)?,
        opened_at: row.get(11)?,
    })
}

pub fn list(conn: &Connection) -> Result<Vec<StockItem>, AppError> {
    let sql = format!("SELECT {COLUMNS} FROM stock_status ORDER BY expires IS NULL, expires, item");
    let mut stmt = conn.prepare(&sql)?;
    let items = stmt.query_map([], from_row)?.collect::<Result<_, _>>()?;
    Ok(items)
}

pub fn for_ingredients(conn: &Connection, ingredient_ids: &[i64]) -> Result<Vec<StockItem>, AppError> {
    if ingredient_ids.is_empty() {
        return Ok(Vec::new());
    }
    let marks = vec!["?"; ingredient_ids.len()].join(", ");
    let sql = format!(
        "SELECT {COLUMNS} FROM stock_status WHERE ingredient_id IN ({marks}) ORDER BY expires IS NULL, expires, item"
    );
    let mut stmt = conn.prepare(&sql)?;
    let items = stmt
        .query_map(params_from_iter(ingredient_ids), from_row)?
        .collect::<Result<_, _>>()?;
    Ok(items)
}

pub fn remove(conn: &Connection, id: i64) -> Result<(), AppError> {
    match conn.execute("DELETE FROM stock WHERE id = ?1", [id])? {
        0 => Err(AppError::NotFound("no such stock item")),
        _ => Ok(()),
    }
}

pub fn mark_opened(conn: &Connection, id: i64) -> Result<(), AppError> {
    let changed = conn.execute(
        "UPDATE stock SET opened_at = strftime('%Y-%m-%dT%H:%M:%SZ', 'now') WHERE id = ?1 AND opened_at IS NULL",
        [id],
    )?;
    match changed {
        0 => conn
            .query_row("SELECT 1 FROM stock WHERE id = ?1", [id], |_| Ok(()))
            .map_err(AppError::from),
        _ => Ok(()),
    }
}

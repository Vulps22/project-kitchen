use rusqlite::Connection;
use serde::Serialize;

use crate::error::AppError;
use crate::ingredients::capitalised;

#[derive(Serialize)]
pub struct Warning {
    pub name: String,
    pub ingredient_id: Option<i64>,
    pub place: String,
    pub expires: Option<String>,
    pub date_label: Option<String>,
    pub days_left: Option<i64>,
    pub stock_ids: Vec<i64>,
}

struct Row {
    id: i64,
    name: String,
    ingredient_id: Option<i64>,
    place: String,
    expires: Option<String>,
    date_label: Option<String>,
    days_left: Option<i64>,
}

impl Warning {
    fn same_entry(&self, row: &Row) -> bool {
        self.ingredient_id == row.ingredient_id
            && self.name == row.name
            && self.place == row.place
            && self.expires == row.expires
    }
}

pub fn expired(conn: &Connection) -> Result<Vec<Warning>, AppError> {
    let mut stmt = conn.prepare(
        "SELECT s.id, COALESCE(i.name, s.item), s.ingredient_id, s.place, s.expires, s.date_label, s.days_left
         FROM stock_status s LEFT JOIN ingredients i ON i.id = s.ingredient_id
         WHERE s.status = 'off'
         ORDER BY s.expires IS NULL, s.expires, lower(COALESCE(i.name, s.item)), s.place, s.id",
    )?;
    let rows = stmt.query_map([], |r| {
        Ok(Row {
            id: r.get(0)?,
            name: capitalised(&r.get::<_, String>(1)?),
            ingredient_id: r.get(2)?,
            place: r.get(3)?,
            expires: r.get(4)?,
            date_label: r.get(5)?,
            days_left: r.get(6)?,
        })
    })?;

    let mut warnings: Vec<Warning> = Vec::new();
    for row in rows {
        let row = row?;
        match warnings.iter_mut().find(|w| w.same_entry(&row)) {
            Some(warning) => warning.stock_ids.push(row.id),
            None => warnings.push(Warning {
                name: row.name,
                ingredient_id: row.ingredient_id,
                place: row.place,
                expires: row.expires,
                date_label: row.date_label,
                days_left: row.days_left,
                stock_ids: vec![row.id],
            }),
        }
    }
    Ok(warnings)
}

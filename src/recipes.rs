use std::collections::HashMap;

use rusqlite::{Connection, OptionalExtension};
use rusqlite::types::{FromSql, FromSqlError, FromSqlResult, ValueRef};
use serde::{Deserialize, Serialize};

use crate::error::AppError;
use crate::stock::{self, StockItem};

#[derive(Serialize, Deserialize, Clone, Copy, PartialEq, Eq, Debug)]
#[serde(rename_all = "lowercase")]
pub enum Opinion {
    None,
    Liked,
    Disliked,
}

impl Opinion {
    fn as_str(self) -> &'static str {
        match self {
            Opinion::None => "none",
            Opinion::Liked => "liked",
            Opinion::Disliked => "disliked",
        }
    }
}

impl FromSql for Opinion {
    fn column_result(value: ValueRef<'_>) -> FromSqlResult<Self> {
        match value.as_str()? {
            "none" => Ok(Opinion::None),
            "liked" => Ok(Opinion::Liked),
            "disliked" => Ok(Opinion::Disliked),
            _ => Err(FromSqlError::InvalidType),
        }
    }
}

#[derive(Serialize, Clone)]
pub struct RecipeSummary {
    pub id: i64,
    pub name: String,
    pub source: String,
    pub card_code: Option<String>,
    pub needed: i64,
    pub have: i64,
    pub missing: Option<String>,
    pub soonest_days_left: Option<i64>,
    pub kcal: Option<f64>,
    pub opinion: Opinion,
}

#[derive(Serialize, Clone)]
pub struct Expiring {
    pub item: String,
    pub days_left: i64,
}

#[derive(Serialize)]
pub struct Ingredient {
    pub id: i64,
    pub name: String,
    pub qty: Option<String>,
    pub alternative_to: Option<i64>,
    pub have: bool,
}

#[derive(Serialize)]
pub struct RecipeDetail {
    #[serde(flatten)]
    pub summary: RecipeSummary,
    pub ingredients: Vec<Ingredient>,
    pub stock: Vec<StockItem>,
}

const SUMMARY_SQL: &str = "
SELECT w.recipe_id, w.recipe, w.source, w.card_code, w.needed, w.have, w.missing,
  (SELECT MIN(s.days_left) FROM recipe_ingredients ri JOIN stock_status s ON s.ingredient_id = ri.ingredient_id
    WHERE ri.recipe_id = w.recipe_id AND s.status = 'ok'),
  (SELECT n.energy_kcal FROM recipe_nutrition n WHERE n.recipe_id = w.recipe_id AND n.variant = 'standard'),
  (SELECT r.opinion FROM recipes r WHERE r.id = w.recipe_id)
FROM what_can_i_cook w";

fn summary_from_row(row: &rusqlite::Row) -> rusqlite::Result<RecipeSummary> {
    Ok(RecipeSummary {
        id: row.get(0)?,
        name: row.get(1)?,
        source: row.get(2)?,
        card_code: row.get(3)?,
        needed: row.get(4)?,
        have: row.get(5)?,
        missing: row.get(6)?,
        soonest_days_left: row.get(7)?,
        kcal: row.get(8)?,
        opinion: row.get(9)?,
    })
}

pub fn summaries(conn: &Connection) -> Result<Vec<RecipeSummary>, AppError> {
    let sql = format!("{SUMMARY_SQL} ORDER BY w.needed - w.have, w.recipe");
    let mut stmt = conn.prepare(&sql)?;
    let rows = stmt.query_map([], summary_from_row)?.collect::<Result<_, _>>()?;
    Ok(rows)
}

pub fn detail(conn: &Connection, id: i64) -> Result<RecipeDetail, AppError> {
    let summary = conn
        .query_row(&format!("{SUMMARY_SQL} WHERE w.recipe_id = ?1"), [id], summary_from_row)
        .optional()?
        .ok_or(AppError::NotFound("no such recipe"))?;

    let mut stmt = conn.prepare(
        "SELECT i.id, i.name, ri.qty, ri.alternative_to,
           EXISTS(SELECT 1 FROM stock_status s WHERE s.ingredient_id = i.id AND s.status != 'off')
         FROM recipe_ingredients ri JOIN ingredients i ON i.id = ri.ingredient_id
         WHERE ri.recipe_id = ?1
         ORDER BY COALESCE(ri.alternative_to, ri.ingredient_id), ri.alternative_to IS NOT NULL, i.name",
    )?;
    let ingredients: Vec<Ingredient> = stmt
        .query_map([id], |row| {
            Ok(Ingredient {
                id: row.get(0)?,
                name: row.get(1)?,
                qty: row.get(2)?,
                alternative_to: row.get(3)?,
                have: row.get(4)?,
            })
        })?
        .collect::<Result<_, _>>()?;

    let ids: Vec<i64> = ingredients.iter().map(|i| i.id).collect();
    let stock = stock::for_ingredients(conn, &ids)?;
    Ok(RecipeDetail { summary, ingredients, stock })
}

pub fn set_opinion(conn: &Connection, id: i64, opinion: Opinion) -> Result<(), AppError> {
    match conn.execute("UPDATE recipes SET opinion = ?2 WHERE id = ?1", rusqlite::params![id, opinion.as_str()])? {
        0 => Err(AppError::NotFound("no such recipe")),
        _ => Ok(()),
    }
}

pub fn expiring_by_recipe(conn: &Connection, within_days: i64) -> Result<HashMap<i64, Vec<Expiring>>, AppError> {
    let mut stmt = conn.prepare(
        "SELECT DISTINCT ri.recipe_id, s.item, s.days_left
         FROM recipe_ingredients ri JOIN stock_status s ON s.ingredient_id = ri.ingredient_id
         WHERE s.status = 'ok' AND s.days_left <= ?1
         ORDER BY s.days_left, s.item",
    )?;
    let mut map: HashMap<i64, Vec<Expiring>> = HashMap::new();
    let rows = stmt.query_map([within_days], |row| {
        Ok((row.get::<_, i64>(0)?, Expiring { item: row.get(1)?, days_left: row.get(2)? }))
    })?;
    for row in rows {
        let (recipe_id, expiring) = row?;
        map.entry(recipe_id).or_default().push(expiring);
    }
    Ok(map)
}
